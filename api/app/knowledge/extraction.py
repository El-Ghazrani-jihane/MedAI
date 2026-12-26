"""Extraction traçable des sources PDF en blocs documentaires non validés."""
from __future__ import annotations

import hashlib
import json
import re
import uuid
from pathlib import Path

import pymupdf

SOURCES = {
    "GL2025_layperson_book_iPDF (v1.1-E).pdf": ("ERC", "2025", "en", "grand_public"),
    "IFRC International First Aid, Resuscitation and Education Guidelines 2025.pdf": ("IFRC", "2025", "en", "referentiel"),
    "icrc_001_0870_protocols.pdf": ("CICR", "2008", "fr", "secouristes_formes"),
}
SCHEMA_VERSION = 1
MAX_CHARS = 1800
# Les erreurs de décodage sont parfois signalées sans exception par MuPDF.
BAD_WARNING = re.compile(r"error|corrupt|truncat|cannot|failed|invalid|broken", re.I)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for part in iter(lambda: f.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def clean(text: str) -> str:
    return "\n".join(" ".join(line.split()) for line in text.splitlines() if line.strip())


def split_blocks(blocks: list[str], limit: int = MAX_CHARS) -> list[str]:
    """Regroupe les paragraphes voisins, sans joindre deux pages.
    Un bloc exceptionnellement long est subdivisé sur des frontières de mots.
    La fidélité clinique et l'ordre de lecture restent à relire.
    """
    units = []
    for block in blocks:
        block = clean(block)
        if not block:
            continue
        if len(block) <= limit:
            units.append(block)
            continue
        for line in block.splitlines():
            words = line.split()
            segment = ""
            for word in words:
                if len(word) > limit:
                    # Evite une troncature silencieuse d'une chaîne anormale.
                    raise ValueError("Mot trop long pour un chunk")
                if segment and len(segment) + len(word) + 1 > limit:
                    units.append(segment)
                    segment = ""
                segment = (segment + " " + word).strip()
            if segment:
                units.append(segment)
    output, current = [], ""
    for unit in units:
        if current and len(current) + len(unit) + 2 > limit:
            output.append(current)
            current = ""
        current = current + "\n\n" + unit if current else unit
    if current:
        output.append(current)
    return output


def record(meta: dict, kind: str, ordinal: int, text: str, **extra) -> dict:
    key = "|".join(map(str, (SCHEMA_VERSION, meta["source_sha256"], meta["page"], kind, ordinal, text)))
    return {
        "id": str(uuid.uuid5(uuid.NAMESPACE_URL, key)),
        "payload": {**meta, "type": kind, "chunk_number": ordinal, "text": text,
                    "status": "unreviewed", "clinical_use": False, **extra},
    }


def check_warnings() -> None:
    warnings = pymupdf.TOOLS.mupdf_warnings(reset=True)
    if BAD_WARNING.search(warnings):
        raise ValueError(f"Erreur de lecture PDF : {warnings[:240]}")


def extract_source(source: Path, output: Path, *, ocr: bool = False) -> dict:
    issuer, year, lang, audience = SOURCES[source.name]
    digest = sha256(source)
    folder = output / "pages" / f"{issuer.lower()}-{digest[:12]}"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "chunks.jsonl"
    temp = folder / "chunks.tmp"
    report = {"source": source.name, "issuer": issuer, "sha256": digest, "pages": 0,
              "chunks": 0, "errors": [], "pages_without_text": [], "visual_pages": 0,
              "table_pages": 0, "ocr_pages": [], "review_pages": []}
    pymupdf.TOOLS.mupdf_display_errors(False)
    pymupdf.TOOLS.mupdf_display_warnings(False)
    pymupdf.TOOLS.mupdf_warnings(reset=True)
    try:
        if issuer == "IFRC":
            from app.knowledge.ifrc_source import verify_ifrc
            verify_ifrc(source)
        with pymupdf.open(source) as doc, temp.open("w", encoding="utf-8") as stream:
            if doc.is_encrypted:
                raise ValueError("PDF protégé")
            report["pages"] = len(doc)
            check_warnings()
            toc = [(title.strip(), page) for _, title, page in doc.get_toc()
                   if title.strip() and page >= 1]
            for page in doc:
                n = page.number + 1
                try:
                    pymupdf.TOOLS.mupdf_warnings(reset=True)
                    blocks = page.get_text("blocks", sort=True)
                    texts = [b[4] for b in blocks if b[6] == 0 and b[4].strip()]
                    image_count = len(page.get_image_info())
                    drawing_count = len(page.get_drawings())
                    check_warnings()
                    # Le rendu complet conserve aussi les dessins vectoriels et les légendes.
                    rendered = folder / f"page-{n:04d}.png"
                    page.get_pixmap(dpi=120, alpha=False).save(rendered)
                    check_warnings()
                    if not texts and ocr and (image_count or drawing_count):
                        tp = page.get_textpage_ocr(language="eng+fra+ara", dpi=200, full=True)
                        texts = [b[4] for b in page.get_text("blocks", textpage=tp, sort=True)
                                 if b[6] == 0 and b[4].strip()]
                        check_warnings()
                        report["ocr_pages"].append(n)
                    heading = next((title for title, p in reversed(toc) if p <= n), "")
                    has_visuals = bool(image_count or drawing_count)
                    if has_visuals:
                        report["visual_pages"] += 1
                    # Les tableaux sont des blocs distincts, avec leur structure de cellules.
                    tables = page.find_tables().tables
                    check_warnings()
                    if tables:
                        report["table_pages"] += 1
                    if not texts:
                        report["pages_without_text"].append(n)
                    if not texts or has_visuals or tables:
                        report["review_pages"].append(n)
                    meta = {
                        "schema_version": SCHEMA_VERSION, "source": source.name,
                        "source_sha256": digest, "issuer": issuer, "edition": year,
                        "language": lang, "audience": audience, "page": n,
                        "section": heading, "page_image": rendered.relative_to(output).as_posix(),
                        "has_visuals": has_visuals, "image_count": image_count,
                        "drawing_count": drawing_count, "ocr_used": n in report["ocr_pages"],
                        "requires_review": True,
                    }
                    items = [record(meta, "text", i, text) for i, text in enumerate(split_blocks(texts), 1)]
                    for i, table in enumerate(tables, 1):
                        rows = table.extract()
                        # La totalité des cellules reste dans le payload ; le texte est indexable.
                        table_text = "\n".join(" | ".join(str(cell or "") for cell in row) for row in rows)
                        if table_text.strip():
                            for j, part in enumerate(split_blocks([table_text]), 1):
                                items.append(record(meta, "table", i * 1000 + j, part,
                                                    table_rows=rows, table_bbox=list(table.bbox)))
                    for item in items:
                        stream.write(json.dumps(item, ensure_ascii=False) + "\n")
                    report["chunks"] += len(items)
                    if n == 1 or n % 50 == 0 or n == len(doc):
                        print(f"{issuer} : pages traitées {n}/{len(doc)} — {report['chunks']} blocs documentaires", flush=True)
                except Exception as exc:
                    report["errors"].append({"page": n, "error": str(exc)[:300]})
                    # Une source dégradée n'est pas indexable, même si certaines pages passent.
                    # Une erreur de décompression rend inutile l'extraction des pages restantes.
                    if "zlib" in str(exc).lower():
                        break
    except Exception as exc:
        report["errors"].append({"page": None, "error": str(exc)[:300]})
    if not report["chunks"]:
        report["errors"].append({"page": None, "error": "Aucun bloc textuel exploitable"})
    if report["errors"]:
        temp.unlink(missing_ok=True)
        target.unlink(missing_ok=True)
        report["chunks"] = 0
        report["status"] = "blocked"
    else:
        temp.replace(target)
        report["chunks_file"] = target.relative_to(output).as_posix()
        report["status"] = "extracted"
    return report


def extract_all(docs: Path, output: Path, *, allow_partial: bool = False, ocr: bool = False) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    manifest_path = output / "manifest.json"
    manifest_path.unlink(missing_ok=True)
    reports = []
    for filename in SOURCES:
        path = docs / filename
        if not path.is_file():
            reports.append({"source": filename, "status": "blocked", "chunks": 0,
                            "errors": [{"error": "Fichier absent"}]})
        else:
            reports.append(extract_source(path, output, ocr=ocr))
        print(f"{filename}: {reports[-1]['status']} — {reports[-1]['chunks']} chunks", flush=True)
    complete = all(r["status"] == "extracted" for r in reports)
    combined = output / "chunks.jsonl"
    with combined.open("wb") as out:
        for r in reports:
            if r["status"] == "extracted":
                with (output / r["chunks_file"]).open("rb") as src:
                    for line in src:
                        out.write(line)
    manifest = {"schema_version": SCHEMA_VERSION, "complete": complete, "sources": reports,
                "chunk_count": sum(r["chunks"] for r in reports), "chunks_sha256": sha256(combined)}
    temp = output / "manifest.tmp"
    temp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(manifest_path)
    if not complete and not allow_partial:
        raise RuntimeError("Extraction incomplète : voir manifest.json. Indexation bloquée par défaut.")
    return manifest
