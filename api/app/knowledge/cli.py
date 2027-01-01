"""Commandes Docker : extraction, indexation, recherche et préparation de revue."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def index(output: Path, docs: Path, allow_partial: bool) -> None:
    from app.knowledge.extraction import sha256
    from app.knowledge.ifrc_source import extracted_ifrc_digest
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
    ifrc_sha = extracted_ifrc_digest(docs, manifest)
    if manifest["chunk_count"] == 0:
        raise RuntimeError("Aucun chunk indexable.")
    rows = [json.loads(line) for line in chunks.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(rows) != manifest["chunk_count"] or len({r["id"] for r in rows}) != len(rows):
        raise RuntimeError("Nombre ou identifiants de chunks incohérents.")
    for row in rows:
        p = row["payload"]
        if (p.get("source_sha256") not in sources or p.get("source") != sources[p["source_sha256"]]
                or p.get("status") != "unreviewed" or p.get("clinical_use") is not False):
            raise RuntimeError("Le corpus ne peut contenir que les sources documentaires non validées.")
    db = q.client()
    q.ensure_collection(db, q.KNOWLEDGE)
    q.ensure_collection(db, q.PROTOCOLS)
    pending = q.pending_documents(db, rows)
    print(f"Déjà présents : {len(rows) - len(pending)}/{len(rows)} ; à vectoriser : {len(pending)}", flush=True)
    model = BGEEmbedder() if pending else None
    for start in range(0, len(pending), 4):
        batch = pending[start:start + 4]
        vectors = model.encode([row["payload"]["section"] + "\n" + row["payload"]["text"] for row in batch])
        q.upsert_documents(db, batch, vectors, ifrc_sha=ifrc_sha)
        if start % 40 == 0 or start + 4 >= len(pending):
            print(f"Nouveaux points indexés : {min(start + 4, len(pending))}/{len(pending)}", flush=True)
    print(json.dumps(q.enrich_documents(db, ifrc_sha=ifrc_sha), ensure_ascii=False))
    print("Indexation terminée ; corpus non validé. Les anciennes versions ne sont pas supprimées automatiquement.")


def run() -> None:
    from app.knowledge.review_catalog import SCENARIOS, AUDIENCES, FOCUSES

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
    search.add_argument("--scenario", choices=SCENARIOS)
    search.add_argument("--review-audience", choices=AUDIENCES, default="grand_public")
    search.add_argument("--focus", choices=FOCUSES)
    sub.add_parser("enrich", help="Ajoute les métadonnées aux points existants, sans embeddings")
    review = sub.add_parser("review", help="Exporte les dossiers de relecture non cliniques")
    review.add_argument("--scenario", choices=SCENARIOS)
    review.add_argument("--drafts", type=Path, default=Path("/data/fiches/brouillons"))
    pack = sub.add_parser("review-pack", help="Prépare les dossiers et gabarits non exécutables pour le validateur")
    pack.add_argument("--scenario", choices=SCENARIOS)
    pack.add_argument("--drafts", type=Path, default=Path("/data/fiches/brouillons"))
    workspace = sub.add_parser("review-workspace", help="Atelier HTML local de rédaction des brouillons")
    workspace.add_argument("--scenario", choices=SCENARIOS)
    workspace.add_argument("--drafts", type=Path, default=Path("/data/fiches/brouillons"))
    draft_check = sub.add_parser("check-draft", help="Contrôle technique d'un brouillon, sans approbation")
    draft_check.add_argument("file", type=Path)
    for name, help_text in (
        ("protocol-readiness", "Vérifie la couverture des fiches signées sans publication"),
        ("preflight-protocol", "Contrôle une fiche signée avant publication, en lecture seule"),
    ):
        command = sub.add_parser(name, help=help_text)
        command.add_argument("--directory", type=Path, default=Path("/data/fiches/approuvees"))
        command.add_argument("--trusted-keys", type=Path, default=Path("/data/config/trusted_reviewers.json"))
        if name == "preflight-protocol":
            command.add_argument("file", type=Path)
    sub.add_parser("init")
    sub.add_parser("status")
    sub.add_parser("download-model")
    sub.add_parser("protocol-schema", help="Schéma JSON de signature et validation")
    approved = sub.add_parser("publish-protocol", help="Indexe les métadonnées d'une fiche signée, déjà approuvée")
    approved.add_argument("file", type=Path)
    approved.add_argument("--directory", type=Path, default=Path("/data/fiches/approuvees"))
    approved.add_argument("--trusted-keys", type=Path, default=Path("/data/config/trusted_reviewers.json"))
    verify = sub.add_parser("verify-ifrc", help="Vérifie le PDF IFRC local avant remplacement")
    verify.add_argument("--file", type=Path)
    sub.add_parser("audit", help="Bilan documentaire sans embeddings")
    args = parser.parse_args()

    if args.command == "extract":
        from app.knowledge.extraction import extract_all
        extract_all(args.docs, args.output, allow_partial=args.allow_partial, ocr=args.ocr)
    elif args.command == "protocol-schema":
        from app.guardrails.protocols import SignedProtocol
        print(json.dumps(SignedProtocol.model_json_schema(), ensure_ascii=False, indent=2))
    elif args.command == "verify-ifrc":
        from app.knowledge.ifrc_source import IFRC_FILENAME, verify_ifrc
        print(json.dumps(verify_ifrc(args.file or args.docs / IFRC_FILENAME, full=True), indent=2))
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
        elif args.command == "review-pack":
            from app.knowledge.approval_workflow import export_approval_pack
            print(json.dumps(export_approval_pack(db, args.drafts, args.output / "approval-review",
                                                  args.scenario), ensure_ascii=False, indent=2))
        elif args.command == "review-workspace":
            from app.knowledge.review_workspace import export_workspace
            print(json.dumps(export_workspace(db, args.drafts, args.output / "review-workspace",
                                              args.scenario), ensure_ascii=False, indent=2))
        elif args.command == "check-draft":
            from app.knowledge.review_workspace import check_draft
            print(json.dumps(check_draft(db, args.file), ensure_ascii=False, indent=2))
        elif args.command == "protocol-readiness":
            from app.knowledge.approval_workflow import readiness
            print(json.dumps(readiness(db, args.directory, args.trusted_keys), ensure_ascii=False, indent=2))
        elif args.command == "preflight-protocol":
            from app.knowledge.approval_workflow import preflight
            print(json.dumps(preflight(db, args.file, args.directory, args.trusted_keys), ensure_ascii=False, indent=2))
        elif args.command == "publish-protocol":
            from app.guardrails.protocols import publish
            print("Fiche indexée :", publish(db, args.file, args.directory, args.trusted_keys))
        elif args.command == "status":
            for collection in (q.KNOWLEDGE, q.PROTOCOLS):
                print(f"{collection}: " + (str(db.count(collection, exact=True).count) + " points"
                      if db.collection_exists(collection) else "absente"))
        elif args.command == "enrich":
            from app.knowledge.ifrc_source import extracted_ifrc_digest
            manifest_path = args.output / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
            print(json.dumps(q.enrich_documents(db, ifrc_sha=extracted_ifrc_digest(args.docs, manifest)),
                             ensure_ascii=False, indent=2))
        elif args.command == "audit":
            from app.knowledge.review import audit
            print(json.dumps(audit(db, args.output), ensure_ascii=False, indent=2))
        elif args.command == "review":
            from app.knowledge.review import export_review
            print(json.dumps(export_review(db, args.drafts, args.output / "review",
                                           args.scenario), ensure_ascii=False, indent=2))
        elif args.command == "search":
            if not args.query.strip():
                parser.error("Requête vide")
            if not 1 <= args.limit <= 20:
                parser.error("limit doit être compris entre 1 et 20")
            if (args.focus or args.review_audience != "grand_public") and not args.scenario:
                parser.error("--focus et un public spécifique nécessitent --scenario")
            conditions = q.document_conditions(args.issuer, args.scenario, args.review_audience, args.focus)
            # Ne pas charger BGE-M3 si aucun candidat n'est autorisé par les filtres.
            if db.count(q.KNOWLEDGE, count_filter=q.models.Filter(must=conditions), exact=True).count == 0:
                print("Aucun candidat documentaire correspondant aux filtres. Vérifier le catalogue ou compléter les sources.")
                return
            from app.services.embedding_service import BGEEmbedder
            vector = BGEEmbedder().encode([args.query])[0]
            print("Recherche documentaire uniquement, pas de consigne médicale.")
            for hit in q.search_documents(db, vector, args.issuer, args.limit,
                                          scenario=args.scenario, audience=args.review_audience,
                                          focus=args.focus):
                p = hit.payload
                print(json.dumps({"score_rrf": hit.score, "id": hit.id, "source": p["source"],
                                  "page": p["page"], "section": p["section"],
                                  "status": p["status"], "page_image": p["page_image"],
                                  "review_topics": p.get("review_topics", []),
                                  "review_focus": p.get("review_focus", []),
                                  "review_context": p.get("review_context", "non_classe"),
                                  "extrait": p["text"][:400]}, ensure_ascii=False))


if __name__ == "__main__":
    run()
