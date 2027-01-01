"""Atelier local pour rédiger et vérifier des brouillons, jamais pour guider un patient."""
from __future__ import annotations

import json
from pathlib import Path

from app.guardrails.protocols import DraftProtocol, verify_sources
from app.knowledge.approval_workflow import worksheet

FIELDS = ("evidence_public", "evidence_reference_only", "evidence_contextual_only")
CATEGORIES = ("grand_public", "referentiel", "contexte_specifique")


def check_draft(db, path: Path) -> dict:
    if path.stat().st_size > 256_000:
        raise ValueError("Brouillon trop volumineux")
    draft = DraftProtocol.model_validate_json(path.read_bytes())
    verify_sources(db, draft)
    return {"structurally_valid": True, "clinical_use": False, "approval_granted": False,
            "publication_performed": False, "fiche_id": draft.fiche_id, "version": draft.version,
            "steps": len(draft.steps), "languages": list(draft.steps[0].text),
            "note": "Schéma et références contrôlés. Le contenu et l'applicabilité restent à valider humainement."}


def evidence_cards(records: list[dict], hits: list) -> list[dict]:
    """Joindre uniquement le texte exact du point documentaire attendu."""
    points = {str(hit.id): hit.payload or {} for hit in hits}
    cards = []
    for record in records:
        hit = points.get(record["chunk_id"], {})
        if (hit.get("status") != "unreviewed" or hit.get("clinical_use") is not False
                or any(hit.get(k) != record[k] for k in ("source", "issuer", "source_sha256", "page"))
                or not isinstance(hit.get("text"), str) or not hit["text"].strip()):
            raise ValueError("Référence modifiée ou absente ; relancer l'export documentaire")
        cards.append({**record, "excerpt": hit["text"], "section": hit.get("section", "")})
    return cards


def seed_review_draft(report: dict, cards: list[dict]) -> dict:
    """Préparer les blocs déjà rédigés ; ne déduire aucun geste ni transition."""
    draft = worksheet(report)
    # Les références du brouillon original doivent effectivement exister dans
    # les documents exportés. Une simple proximité de page n'est jamais suffisante.
    known = {(c["chunk_id"], c["source_sha256"], c["page"]): c for c in cards}
    for block in report.get("review_candidate", {}).get("blocks", []):
        refs = [{"chunk_id": r["chunk_id"], "source_sha256": r["source_sha256"], "page": r["page"]}
                for r in block.get("candidate_source_refs", [])
                if (r["chunk_id"], r["source_sha256"], r["page"]) in known]
        phrases = block.get("wording_proposals_fr", []) or [""]
        for i, phrase in enumerate(phrases):
            step_id = "revue_" + block["id"] + (f"_{i+1}" if len(phrases) > 1 else "")
            draft["steps"].append({
                "id": step_id, "text": {"fr": phrase} if phrase else {},
                "choices": [], "sources": refs.copy(), "audio": {}, "metronome_bpm": None,
            })
    # L'entrée, les critères d'applicabilité et les transitions restent vides.
    # La liste représente des sujets à relire, pas un parcours médical.
    return draft


def render_workspace(reports: list[dict]) -> str:
    # Le corpus PDF et les textes saisis sont non fiables. Ce JSON est du texte,
    # jamais du JavaScript interprété. Neutraliser toute fermeture de balise.
    data = json.dumps(reports, ensure_ascii=False).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    template = Path(__file__).with_name("review_editor.html").read_text(encoding="utf-8")
    return template.replace("__MEDAI_REVIEW_DATA__", data, 1)


def export_workspace(db, drafts: Path, output: Path, scenario: str | None = None) -> dict:
    from app.knowledge.review import export_review
    from app.services import qdrant_service as q

    reports = export_review(db, drafts, output / "references", scenario)
    data = []
    for key in reports:
        report = json.loads((output / "references" / f"{key}.json").read_text(encoding="utf-8"))
        refs = [{**ref, "category": category}
                for field, category in zip(FIELDS, CATEGORIES, strict=True)
                for ref in report[field]]
        ids = list(dict.fromkeys(ref["chunk_id"] for ref in refs))
        hits = []
        for start in range(0, len(ids), 128):
            hits.extend(db.retrieve(q.KNOWLEDGE, ids=ids[start:start+128],
                                    with_payload=True, with_vectors=False))
        cards = evidence_cards(refs, hits)
        data.append({"scenario": key, "title": report.get("title", key),
                     "notes": report.get("review_note", ""),
                     "blocks": report.get("review_candidate", {}).get("blocks", []),
                     "draft": seed_review_draft(report, cards), "evidence": cards})
    output.mkdir(parents=True, exist_ok=True)
    path = output / "atelier.html"
    temp = path.with_suffix(".tmp")
    temp.write_text(render_workspace(data), encoding="utf-8")
    temp.replace(path)
    return {"clinical_use": False, "approval_granted": False, "output": str(path),
            "scenarios": len(data), "references": sum(len(x["evidence"]) for x in data),
            "note": "Atelier hors ligne ; aucun protocole signé ni publié. Exporter les brouillons avant de fermer."}
