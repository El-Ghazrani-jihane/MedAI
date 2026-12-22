"""Identification locale du référentiel IFRC 2025.

Le catalogue est basé sur le sommaire de l'édition officielle anglaise de
594 pages. La vérification structurelle n'est ni une signature numérique de
l'IFRC ni une validation clinique. Toute autre édition exige une relecture.
"""
from pathlib import Path
import re

IFRC_FILENAME = "IFRC International First Aid, Resuscitation and Education Guidelines 2025.pdf"
IFRC_URL = "https://www.ifrc.org/sites/default/files/2026-03/IFRC%20International%20First%20Aid,%20Resuscitation%20and%20Education%20Guidelines%202025.pdf"
IFRC_PAGE_COUNT = 594
# Pages physiques (numérotation à partir de 1), d'après le sommaire officiel.
# Chapitres entiers : informations de référence à relire, jamais instructions.
IFRC_SECTIONS = {
    "inconscience": (152, 157, "Unresponsive and breathing normally"),
    "arret_cardiaque": (158, 185, "Unresponsive and abnormal breathing (adolescent and adult)"),
    "etouffement": (238, 244, "Choking"),
    "hemorragie": (256, 266, "Severe bleeding"),
    "brulure": (288, 298, "Burns"),
    "avc": (366, 375, "Stroke"),
}


def normal(text: str) -> str:
    return re.sub(r"\W+", " ", text.casefold()).strip()


def verify_ifrc(path: Path, *, full: bool = False) -> dict:
    """Vérifie la pagination, les titres et les erreurs de décodage."""
    import pymupdf
    from app.knowledge.extraction import sha256, check_warnings

    pymupdf.TOOLS.mupdf_display_errors(False)
    pymupdf.TOOLS.mupdf_display_warnings(False)
    pymupdf.TOOLS.mupdf_warnings(reset=True)
    with pymupdf.open(path) as doc:
        if doc.is_encrypted or doc.is_repaired or len(doc) != IFRC_PAGE_COUNT:
            raise ValueError("PDF IFRC illisible, réparé ou pagination différente de l'édition attendue.")
        check_warnings()
        for topic, (start, _, heading) in IFRC_SECTIONS.items():
            text = doc[start - 1].get_text(sort=True)
            check_warnings()
            if normal(heading) not in normal(text):
                raise ValueError(f"Repère IFRC non reconnu : {topic}, page {start}.")
        if full:
            for page in doc:
                page.get_text()
                check_warnings()
    return {"issuer": "IFRC", "edition": "2025", "page_count": IFRC_PAGE_COUNT,
            "source_sha256": sha256(path), "reference_url": IFRC_URL,
            "structural_check": "passed", "clinical_use": False}


def extracted_ifrc_digest(docs: Path, manifest: dict) -> str | None:
    """Ne classe que la version réellement présente et extraite dans ce lot."""
    sources = [s for s in manifest.get("sources", [])
               if s.get("source") == IFRC_FILENAME and s.get("status") == "extracted"]
    if not sources:
        return None
    if len(sources) != 1 or sources[0].get("issuer") != "IFRC":
        raise ValueError("Manifeste IFRC incohérent.")
    report = verify_ifrc(docs / IFRC_FILENAME)
    if report["source_sha256"] != sources[0].get("sha256"):
        raise ValueError("Le PDF IFRC a changé depuis extract.")
    return report["source_sha256"]
