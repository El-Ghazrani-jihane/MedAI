"""Préparer les dossiers de relecture des six fiches. Aucun geste médical émis."""
from __future__ import annotations

import json
from pathlib import Path

from app.knowledge.review_catalog import AUDIENCES, SCENARIOS, CATALOG_VERSION
from app.services import qdrant_service as q


def evidence_refs(db, scenario: str, audience: str, focus: str | None = None) -> list[dict]:
    records = q.document_records(db, q.document_conditions(
        scenario=scenario, audience=audience, focus=focus))
    refs = []
    for hit in records:
        p = hit.payload
        refs.append({"chunk_id": str(hit.id), "source": p["source"], "issuer": p["issuer"],
                     "source_sha256": p["source_sha256"], "page": p["page"],
                     "page_image": p.get("page_image"), "chunk_number": p.get("chunk_number"),
                     "review_context": p["review_context"], "review_focus": p["review_focus"],
                     "status": "unreviewed", "clinical_use": False})
    return sorted(refs, key=lambda x: (x["issuer"], x["page"], x["chunk_number"] or 0, x["chunk_id"]))


def export_review(db, draft_dir: Path, output: Path, scenario: str | None = None) -> dict:
    """Rapport local contenant des références, jamais des consignes exécutables."""
    if scenario is not None and scenario not in SCENARIOS:
        raise ValueError("Scénario de revue inconnu")
    summary = {}
    output.mkdir(parents=True, exist_ok=True)
    for key in ([scenario] if scenario else SCENARIOS):
        draft = json.loads((draft_dir / f"{key}.json").read_text(encoding="utf-8"))
        if (draft.get("scenario") != key or draft.get("status") != "draft" or
                draft.get("clinical_use") is not False or draft.get("steps") != [] or
                draft.get("approval") is not None):
            raise ValueError(f"Brouillon {key} inattendu : jamais publié comme protocole")
        public = evidence_refs(db, key, AUDIENCES[0])
        restricted = evidence_refs(db, key, AUDIENCES[1])
        report = {
            **draft,
            "catalogue": CATALOG_VERSION,
            "evidence_public": public,
            "evidence_contextual_only": restricted,
            "review_state": "candidate_pages_to_review" if public else "public_source_missing",
            "clinical_use": False,
        }
        path = output / f"{key}.json"
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(path)
        summary[key] = {"public_candidates": len(public), "contextual_candidates": len(restricted),
                        "state": report["review_state"], "output": path.name}
    return summary
