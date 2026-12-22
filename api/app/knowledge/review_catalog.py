"""Repères documentaires vérifiés par lecture des pages (pas de validation clinique).

Les règles sont liées au SHA-256 exact de chaque PDF et à sa pagination physique.
Une autre édition doit être reclassée. Aucune classification automatique de gestes.
"""
from collections import defaultdict
import re

from app.knowledge.ifrc_source import IFRC_SECTIONS, IFRC_FILENAME

CATALOG_VERSION = "s2-review-2"
SCENARIOS = {
    "arret_cardiaque": "Arrêt cardiaque",
    "etouffement": "Étouffement",
    "hemorragie": "Hémorragie externe",
    "brulure": "Brûlure",
    "inconscience": "Inconscience",
    "avc": "AVC",
}
AUDIENCES = ("grand_public", "secouristes_formes", "referentiel")
FOCUSES = ("reconnaissance", "guidage", "evaluation", "contexte")
ERC_SHA = "b5a39510ef33ecacd94591bc01c179ed4aaf5fcb3f0a3a9edaf5968aca2e5afb"
CICR_SHA = "b7a3434f29dd08674ff7a267e6d06628df9e090606f1fb46e3a93568a13d4d34"

# Repères au niveau page : un bloc de la page peut néanmoins être non pertinent.
# Les pages ALS, don d'organes, introduction et annexes ne sont pas sélectionnées.
# CICR 2008 : contexte de violence, réservé à la consultation documentaire.
RULES = (
    (ERC_SHA, "ERC", "grand_public", "secours_grand_public", "arret_cardiaque", "contexte", (22,)),
    (ERC_SHA, "ERC", "grand_public", "secours_grand_public", "arret_cardiaque", "reconnaissance", (23,)),
    (ERC_SHA, "ERC", "grand_public", "secours_grand_public", "arret_cardiaque", "guidage", (23, 24, 25, 26, 27, 28)),
    (ERC_SHA, "ERC", "grand_public", "secours_grand_public", "etouffement", "reconnaissance", (56, 59)),
    (ERC_SHA, "ERC", "grand_public", "secours_grand_public", "etouffement", "guidage", (58, 59)),
    (ERC_SHA, "ERC", "grand_public", "secours_grand_public", "hemorragie", "evaluation", (55, 57)),
    (ERC_SHA, "ERC", "grand_public", "secours_grand_public", "inconscience", "reconnaissance", (55, 57)),
    (ERC_SHA, "ERC", "grand_public", "secours_grand_public", "inconscience", "guidage", (55,)),
    (CICR_SHA, "CICR", "secouristes_formes", "conflit_arme_traumatologie", "hemorragie", "evaluation", (172, 173)),
    (CICR_SHA, "CICR", "secouristes_formes", "conflit_arme_traumatologie", "hemorragie", "guidage", tuple(range(174, 180))),
    (CICR_SHA, "CICR", "secouristes_formes", "conflit_arme_traumatologie", "brulure", "evaluation", (215, 216, 217)),
    (CICR_SHA, "CICR", "secouristes_formes", "conflit_arme_traumatologie", "brulure", "guidage", (215, 217, 218)),
    (CICR_SHA, "CICR", "secouristes_formes", "conflit_arme_traumatologie", "inconscience", "evaluation", (181, 182)),
    (CICR_SHA, "CICR", "secouristes_formes", "conflit_arme_traumatologie", "inconscience", "guidage", (163, 164)),
    (CICR_SHA, "CICR", "secouristes_formes", "conflit_arme_traumatologie", "etouffement", "evaluation", (159, 160, 161)),
)
# Pas de repère grand public identifié dans les deux PDF lisibles pour
# brûlure et AVC. Pas de fausse classification ni de repli vers le texte libre.
_BY_PAGE = defaultdict(list)
for digest, issuer, audience, context, topic, focus, pages in RULES:
    for page in pages:
        _BY_PAGE[digest, issuer, page].append((audience, context, topic, focus))


def review_key(scenario: str, audience: str, focus: str | None = None) -> str:
    if scenario not in SCENARIOS or audience not in AUDIENCES or (focus is not None and focus not in FOCUSES):
        raise ValueError("Scénario, public ou catégorie de revue inconnu")
    return f"{scenario}|{audience}|{focus or 'all'}"


def catalog_fields(payload: dict, ifrc_sha: str | None = None) -> dict:
    """Ajoute des étiquettes de revue, pas des étiquettes de validation clinique."""
    entries = _BY_PAGE.get((payload.get("source_sha256"), payload.get("issuer"), payload.get("page")), [])
    # L'IFRC est destiné aux concepteurs/formateurs. Il n'est pas assimilé
    # aux consignes grand public. L'empreinte est vérifiée par le CLI.
    if (ifrc_sha and re.fullmatch(r"[0-9a-f]{64}", ifrc_sha)
            and payload.get("source_sha256") == ifrc_sha
            and payload.get("issuer") == "IFRC" and payload.get("source") == IFRC_FILENAME):
        page = payload.get("page")
        if isinstance(page, int):
            entries = [("referentiel", "referentiel_ifrc", topic, "contexte")
                       for topic, (start, end, _) in IFRC_SECTIONS.items() if start <= page <= end]
    keys = set()
    for audience, _, scenario, focus in entries:
        keys.add(review_key(scenario, audience))
        keys.add(review_key(scenario, audience, focus))
    return {
        "review_catalog": CATALOG_VERSION,
        "review_keys": sorted(keys),
        "review_topics": sorted({e[2] for e in entries}),
        "review_focus": sorted({e[3] for e in entries}),
        "review_audience": entries[0][0] if entries else "non_classe",
        "review_context": entries[0][1] if entries else "non_classe",
        "review_level": "page_candidate" if entries else "unclassified",
    }
