"""Commandes Docker : extract, init, index, search, status et download-model."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def index(output: Path, docs: Path, allow_partial: bool) -> None:
    from app.knowledge.extraction import sha256
    from app.services.embedding_service import BGEEmbedder
    from app.services import qdrant_service as q

    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    if not manifest["complete"] and not allow_partial:
        raise RuntimeError("Sources incomplètes : corriger les PDF ou utiliser --allow-partial pour un test.")
    chunks = output / "chunks.jsonl"
    if sha256(chunks) != manifest["chunks_sha256"]:
        raise RuntimeError("Le fichier chunks.jsonl ne correspond pas au manifeste.")
    sources = {s["sha256"]: s["source"] for s in manifest["sources"] if s["status"] == "extracted"}
    for digest, filename in sources.items():
        if sha256(docs / filename) != digest:
            raise RuntimeError(f"{filename} a changé : relancer extract.")
    if manifest["chunk_count"] == 0:
        raise RuntimeError("Aucun chunk indexable.")
    rows = [json.loads(line) for line in chunks.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(rows) != manifest["chunk_count"] or len({r["id"] for r in rows}) != len(rows):
        raise RuntimeError("Nombre ou identifiants de chunks incohérents.")
    for row in rows:
        p = row["payload"]
        if p.get("source_sha256") not in sources or p.get("status") != "unreviewed" or p.get("clinical_use") is not False:
            raise RuntimeError("Le corpus ne peut contenir que les sources documentaires non validées.")
    db = q.client()
    q.ensure_collection(db, q.KNOWLEDGE)
    q.ensure_collection(db, q.PROTOCOLS)
    model = BGEEmbedder()
    for start in range(0, len(rows), 4):
        batch = rows[start:start + 4]
        vectors = model.encode([row["payload"]["section"] + "\n" + row["payload"]["text"] for row in batch])
        q.upsert_documents(db, batch, vectors)
        if start % 40 == 0 or start + 4 >= len(rows):
            print(f"Indexés : {min(start + 4, len(rows))}/{len(rows)}", flush=True)
    print("Indexation terminée ; corpus non validé. Les anciennes versions ne sont pas supprimées automatiquement.")


def run() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docs", type=Path, default=Path("/docs"))
    parser.add_argument("--output", type=Path, default=Path("/data/knowledge"))
    sub = parser.add_subparsers(dest="command", required=True)
    extraction = sub.add_parser("extract")
    extraction.add_argument("--allow-partial", action="store_true")
    extraction.add_argument("--ocr", action="store_true")
    insertion = sub.add_parser("index")
    insertion.add_argument("--allow-partial", action="store_true")
    search = sub.add_parser("search")
    search.add_argument("query")
    search.add_argument("--issuer", choices=["ERC", "IFRC", "CICR"])
    search.add_argument("--limit", type=int, default=5)
    sub.add_parser("init")
    sub.add_parser("status")
    sub.add_parser("download-model")
    args = parser.parse_args()

    if args.command == "extract":
        from app.knowledge.extraction import extract_all
        extract_all(args.docs, args.output, allow_partial=args.allow_partial, ocr=args.ocr)
    elif args.command == "download-model":
        from app.services.embedding_service import download_model
        download_model()
    elif args.command == "index":
        index(args.output, args.docs, args.allow_partial)
    else:
        from app.services import qdrant_service as q
        db = q.client()
        if args.command == "init":
            for collection in (q.KNOWLEDGE, q.PROTOCOLS):
                q.ensure_collection(db, collection)
                print(f"Collection prête : {collection}")
        elif args.command == "status":
            for collection in (q.KNOWLEDGE, q.PROTOCOLS):
                print(f"{collection}: " + (str(db.count(collection, exact=True).count) + " points"
                      if db.collection_exists(collection) else "absente"))
        elif args.command == "search":
            if not args.query.strip():
                parser.error("Requête vide")
            from app.services.embedding_service import BGEEmbedder
            vector = BGEEmbedder().encode([args.query])[0]
            print("Recherche documentaire uniquement, pas de consigne médicale.")
            for hit in q.search_documents(db, vector, args.issuer, args.limit):
                p = hit.payload
                print(json.dumps({"score_rrf": hit.score, "id": hit.id, "source": p["source"],
                                  "page": p["page"], "section": p["section"],
                                  "status": p["status"], "page_image": p["page_image"],
                                  "extrait": p["text"][:400]}, ensure_ascii=False))


if __name__ == "__main__":
    run()
