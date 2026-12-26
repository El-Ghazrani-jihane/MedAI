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
        restricted = evidence_refs(db, key, "secouristes_formes")
        reference = evidence_refs(db, key, "referentiel")
        report = {
            **draft,
            "catalogue": CATALOG_VERSION,
            "evidence_public": public,
            "evidence_contextual_only": restricted,
            "evidence_reference_only": reference,
            "review_state": ("candidate_pages_to_review" if public else
                             "reference_only_to_adapt" if reference else "public_source_missing"),
            "clinical_use": False,
        }
        path = output / f"{key}.json"
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(path)
        summary[key] = {"public_candidates": len(public), "contextual_candidates": len(restricted), "reference_candidates": len(reference),
                        "state": report["review_state"], "output": path.name}
    return summary


def audit(db, output: Path) -> dict:
    """Inventaire des sources et de la couverture documentaire, sans texte médical."""
    manifest_path = output / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    all_docs = db.collection_exists(q.KNOWLEDGE)
    raw_count = db.count(q.KNOWLEDGE, exact=True).count if all_docs else 0
    clinical_count = db.count(q.PROTOCOLS, exact=True).count if db.collection_exists(q.PROTOCOLS) else None
    sources = {}
    catalog_current = catalog_outdated = 0
    if all_docs:
        for point in q.document_records(db, q.document_conditions()):
            p = point.payload
            if p.get("review_catalog") == CATALOG_VERSION:
                catalog_current += 1
            else:
                catalog_outdated += 1
            key = (p.get("issuer", "unknown"), p.get("source_sha256", "unknown"))
            entry = sources.setdefault(key, {"issuer": key[0], "sha256": key[1], "points": 0,
                                             "page_candidates": 0})
            entry["points"] += 1
            entry["page_candidates"] += bool(p.get("review_keys") and p.get("review_catalog") == CATALOG_VERSION)
    # Comparer les identifiants attendus du manifeste aux points enregistrés.
    # Le nombre total ne suffit pas : des éditions précédentes peuvent subsister.
    index_state = "manifest_missing"
    expected = present = None
    if manifest:
        from app.knowledge.extraction import sha256
        chunks = output / "chunks.jsonl"
        if not chunks.is_file() or sha256(chunks) != manifest.get("chunks_sha256"):
            index_state = "manifest_invalid"
        else:
            rows = [json.loads(line) for line in chunks.read_text(encoding="utf-8").splitlines() if line.strip()]
            expected = len(rows)
            if expected != manifest.get("chunk_count") or len({r["id"] for r in rows}) != expected:
                index_state = "manifest_invalid"
            else:
                present = 0
                if all_docs:
                    for i in range(0, expected, 128):
                        batch = rows[i:i + 128]
                        points = db.retrieve(q.KNOWLEDGE, ids=[r["id"] for r in batch],
                                             with_payload=True, with_vectors=False)
                        wanted = {r["id"]: r["payload"] for r in batch}
                        present += sum(
                            point.payload.get("status") == "unreviewed"
                            and point.payload.get("clinical_use") is False
                            and all(point.payload.get(k) == wanted[str(point.id)].get(k)
                                    for k in ("source", "source_sha256", "page", "text"))
                            for point in points if point.payload and str(point.id) in wanted)
                index_state = ("indexed" if present == expected and expected > 0 else "incomplete")
    coverage = {}
    for scenario in SCENARIOS:
        coverage[scenario] = {audience: (db.count(q.KNOWLEDGE, exact=True, count_filter=q.models.Filter(
            must=q.document_conditions(scenario=scenario, audience=audience))).count if all_docs else 0)
            for audience in AUDIENCES}
    report = {"clinical_use": False, "catalogue": CATALOG_VERSION,
              "manifest_complete": manifest.get("complete", False),
              "extraction": [{"source": s.get("source"), "status": s.get("status"), "chunks": s.get("chunks")}
                             for s in manifest.get("sources", [])],
              "knowledge_points": raw_count, "protocol_points": clinical_count,
              "catalog_current_points": catalog_current, "catalog_outdated_points": catalog_outdated,
              "index_state": index_state, "expected_manifest_points": expected,
              "present_manifest_points": present,
              "missing_manifest_points": expected - present if expected is not None and present is not None else None,
              "sources_indexed": sorted(sources.values(), key=lambda s: (s["issuer"], s["sha256"])),
              "scenario_coverage": coverage,
              "note": "Couverture documentaire uniquement. Aucun contrôle clinique ni autorisation de guidage."}
    output.mkdir(parents=True, exist_ok=True)
    temp = output / "audit.tmp"
    temp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(output / "audit.json")
    return report
