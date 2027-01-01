"""Outils de préparation et contrôle technique des fiches, sans approbation générée."""
from __future__ import annotations

import json
from pathlib import Path
from typing import get_args

from app.schemas.agent import Language, Scenario, Victim

LANGUAGES = get_args(Language)
VICTIMS = tuple(v for v in get_args(Victim) if v != "inconnu")
AUDIENCES = {"other": "grand_public", "self": "grand_public_auto_secours"}


def worksheet(report: dict) -> dict:
    """Gabarit volontairement non exécutable ; aucune condition ni consigne présumée."""
    scenario = report["scenario"]
    return {
        "fiche_id": f"{scenario}_adulte_temoin",
        "version": "v1",
        "scenario": scenario,
        "audience": "grand_public",
        "victim_group": "adulte",
        "status": "draft",
        "clinical_use": False,
        "reviewer": "",
        "reviewed_on": None,
        "valid_until": None,
        "entry_conditions": {"consciousness": [], "breathing_normal": []},
        "initial_step": "",
        "steps": [],
    }


def review_markdown(report: dict) -> str:
    """Une liste de vérifications et de références, sans reproduire le texte des gestes."""
    lines = [
        f'# Dossier de relecture — {report.get("title", report["scenario"])}',
        "",
        "**BROUILLON — non utilisable en situation d'urgence.**",
        "",
        "Les documents ci-dessous sont des candidats, pas des consignes validées.",
        "Le professionnel doit consulter le PDF original, vérifier l'applicabilité",
        "et rédiger les étapes. Une signature n'est pas un substitut à cette revue.",
        "",
        "## Contrôles à effectuer",
        "",
        "- [ ] Vérifier l'édition, les droits, les pages et la pertinence de chaque source.",
        "- [ ] Définir le public, l'âge, les critères d'entrée et les exclusions.",
        "- [ ] Vérifier chaque étape, ses transitions, l'arrêt et la reprise du guidage.",
        "- [ ] Valider chaque traduction (FR, AR, darija) et, le cas échéant, l'audio.",
        "- [ ] Tester les situations ambiguës, les erreurs vocales et les changements d'état.",
        "- [ ] Vérifier l'adaptation locale et la transmission aux secours.",
        "- [ ] Faire approuver le contenu par le validateur habilité, avec date et échéance.",
        "",
        "Le moteur actuel sélectionne une seule fiche par scénario, public et groupe d'âge.",
        "Les conditions d'entrée structurées portent sur la conscience et la respiration.",
        "Si d'autres préconditions sont indispensables, laisser la fiche inactive et",
        "demander une adaptation du moteur. Ne jamais les omettre pour publier.",
        "",
        "## Points à examiner par le professionnel",
        "",
    ]
    if report.get("review_note"):
        lines += [report["review_note"], ""]
    candidate = report.get("review_candidate", {})
    if candidate.get("source"):
        lines += [f'PDF de référence du brouillon : {candidate["source"]}. Les pages sont des repères à vérifier.', ""]
    for block in candidate.get("blocks", []):
        pages = ", ".join(str(page) for page in block.get("source_physical_pages", []))
        lines.append(f'- **{block.get("subject_to_review", block.get("id", ""))}** : '
                     f'{block.get("required_clinical_decision", "")}'
                     + (f" (pages PDF : {pages})" if pages else ""))
    lines += ["", "## Références documentaires", "",
              report.get("evidence_origin", "Candidats présents dans l'index Qdrant au moment de l'export."),
              ""]
    for field, title in (
        ("evidence_public", "Candidats grand public"),
        ("evidence_reference_only", "Référentiels à adapter"),
        ("evidence_contextual_only", "Contexte spécifique — ne pas transposer"),
    ):
        lines += [f"### {title}", ""]
        refs = report.get(field, [])
        if not refs:
            lines += ["Aucun candidat indexé dans cette catégorie.", ""]
        for ref in refs:
            lines += [
                f'- {ref["issuer"]} — {ref["source"]}, page PDF {ref["page"]}',
                f'  - chunk_id : `{ref["chunk_id"]}`',
                f'  - source_sha256 : `{ref["source_sha256"]}`',
                f'  - Image locale : {ref.get("page_image") or "non disponible"}',
            ]
        lines.append("")
    lines += [
        "## Cadre de décision à compléter par le professionnel",
        "",
        "- Validateur (nom et qualité) :",
        "- Date, version et échéance :",
        "- Population réellement couverte (âge, témoin ou auto-secours) :",
        "- Conditions d'entrée et exclusions :",
        "- Cas ambigus, nouvelle observation, arrêt et relais :",
        "- Décision : à corriger / refusée / approuvée après examen complet :",
        "",
        "| Étape | Consigne FR / AR / darija | Choix et transitions | Références exactes |",
        "| --- | --- | --- | --- |",
        "| À rédiger | | | |",
        "",
        "## Fichier à compléter",
        "",
        "Le fichier *.payload-draft.json est un exemple de structure vide pour adulte",
        "témoin, et doit être adapté aux populations réellement couvertes par la revue.",
        "Ne pas l'utiliser tel quel. Le professionnel prépare un fichier distinct,",
        "avec une entrée, des étapes courtes, des choix, des références exactes et",
        "des traductions validées. Il ne signe que le contenu réellement approuvé.",
        "",
        "Voir GUIDAGE_A_VALIDER.md et AGENT_MEDAI.md pour le schéma et la publication.",
    ]
    return "\n".join(lines) + "\n"


def export_approval_pack(db, drafts: Path, output: Path, scenario: str | None = None) -> dict:
    from app.knowledge.review import export_review

    # Le rapport documentaire est régénérable. Les gabarits et dossiers de revue
    # peuvent avoir été annotés manuellement : ne jamais les écraser.
    reports = export_review(db, drafts, output / "references", scenario)
    files = {}
    for key, summary in reports.items():
        report = json.loads((output / "references" / f"{key}.json").read_text(encoding="utf-8"))
        artifacts = {
            f"{key}.md": review_markdown(report),
            f"{key}.payload-draft.json": json.dumps(worksheet(report), ensure_ascii=False, indent=2) + "\n",
        }
        states = {}
        for name, contents in artifacts.items():
            try:
                with (output / name).open("x", encoding="utf-8") as stream:
                    stream.write(contents)
                states[name] = "created"
            except FileExistsError:
                states[name] = "preserved_existing"
        files[key] = {**summary, "files": states}
    return {"clinical_use": False, "approval_granted": False, "scenarios": files,
            "note": "Dossiers à remettre au validateur ; aucun protocole signé ou publié."}


def readiness(db, directory: Path, trusted_keys: Path) -> dict:
    """Vérification en lecture seule via la même sélection que le moteur clinique."""
    from app.guardrails.protocols import Registry, exact_matches
    registry = Registry(db, directory, trusted_keys)
    rows = []
    for scenario in get_args(Scenario):
        for subject, audience in AUDIENCES.items():
            for victim in VICTIMS:
                matches = exact_matches(db, scenario, victim, audience)
                available = []
                if len(matches) == 1:
                    available = [language for language in LANGUAGES
                                 if registry.find(scenario, victim, language, subject=subject) is not None]
                status = ("no_indexed_protocol" if not matches else
                          "ambiguous_index" if len(matches) != 1 else
                          "verified_selection" if available else "verification_failed")
                rows.append({"scenario": scenario, "audience": audience, "victim_group": victim,
                             "status": status, "verified_languages": available})
    return {
        "technical_check_only": True,
        "clinical_certification": False,
        "combinations": len(rows),
        "combinations_with_verified_selection": sum(bool(row["verified_languages"]) for row in rows),
        "language_combinations_verified": sum(len(row["verified_languages"]) for row in rows),
        "coverage": rows,
        "note": "Vérification technique de sélection, signature et références ; ne prouve ni l'applicabilité à une situation réelle ni la qualité clinique.",
    }


def preflight(db, path: Path, directory: Path, trusted_keys: Path) -> dict:
    """Contrôle exactement la même fiche signée que publish, sans écrire dans Qdrant."""
    from app.guardrails.protocols import check_publication
    protocol = check_publication(db, path, directory, trusted_keys)
    return {"technical_check_only": True, "publication_performed": False,
            "fiche_id": protocol.fiche_id, "version": protocol.version,
            "scenario": protocol.scenario, "audience": protocol.audience,
            "victim_group": protocol.victim_group, "languages": list(protocol.steps[0].text),
            "steps": len(protocol.steps),
            "note": "Signature, schéma, références et unicité vérifiés ; publication non effectuée."}
