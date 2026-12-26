"""Interface Qdrant partagée ; documents de référence != protocoles validés."""
import os
import json
from collections import defaultdict

from qdrant_client import QdrantClient, models

from app.services.embedding_service import DENSE_SIZE
from app.knowledge.review_catalog import CATALOG_VERSION, catalog_fields, review_key

KNOWLEDGE = os.getenv("QDRANT_KNOWLEDGE_COLLECTION", "medai_knowledge_v1")
PROTOCOLS = os.getenv("QDRANT_PROTOCOL_COLLECTION", "medai_protocols_v1")
if KNOWLEDGE == PROTOCOLS:
    raise RuntimeError("Les collections documentaires et validées doivent être distinctes")


def client(url: str | None = None, timeout: int = 60) -> QdrantClient:
    return QdrantClient(url=url or os.getenv("QDRANT_URL", "http://qdrant:6333"), timeout=timeout, check_compatibility=False, trust_env=False)


def ensure_collection(db: QdrantClient, name: str) -> None:
    if not db.collection_exists(name):
        db.create_collection(
            collection_name=name,
            vectors_config={"dense": models.VectorParams(size=DENSE_SIZE, distance=models.Distance.COSINE)},
            sparse_vectors_config={"sparse": models.SparseVectorParams()},
        )
    params = db.get_collection(name).config.params
    dense = params.vectors.get("dense") if isinstance(params.vectors, dict) else None
    if not dense or dense.size != DENSE_SIZE or dense.distance != models.Distance.COSINE \
            or "sparse" not in (params.sparse_vectors or {}):
        raise RuntimeError(f"Schéma incompatible dans {name} ; aucune suppression automatique.")
    for field in ("status", "issuer", "source_sha256", "scenario", "audience", "review_catalog", "review_keys", "review_audience", "victim_group", "fiche_id", "version", "digest"):
        db.create_payload_index(name, field, models.PayloadSchemaType.KEYWORD, wait=True)


def sparse(v: dict) -> models.SparseVector:
    return models.SparseVector(indices=v["indices"], values=v["values"])


def upsert_documents(db: QdrantClient, rows: list[dict], vectors: list[dict], *, ifrc_sha: str | None = None) -> None:
    points = []
    for row, vector in zip(rows, vectors, strict=True):
        payload = row["payload"]
        if payload.get("status") != "unreviewed" or payload.get("clinical_use") is not False:
            raise ValueError("Le corpus documentaire contient uniquement des blocs non validés")
        points.append(models.PointStruct(id=row["id"], vector={"dense": vector["dense"],
                                         "sparse": sparse(vector)}, payload={**payload, **catalog_fields(payload, ifrc_sha)}))
    db.upsert(collection_name=KNOWLEDGE, points=points, wait=True)


def filter_keyword(field: str, value: str) -> models.FieldCondition:
    return models.FieldCondition(key=field, match=models.MatchValue(value=value))


def hybrid(db: QdrantClient, name: str, vector: dict, *, conditions: list, limit: int = 5):
    if name not in (KNOWLEDGE, PROTOCOLS) or not 1 <= limit <= 20:
        raise ValueError("Collection ou limite invalide")
    # Le filtrage s'applique aux deux branches de la recherche et à la fusion.
    filters = models.Filter(must=conditions)
    candidates = max(20, limit * 4)
    return db.query_points(
        collection_name=name,
        prefetch=[models.Prefetch(query=vector["dense"], using="dense",
                                  filter=filters, limit=candidates),
                  models.Prefetch(query=sparse(vector), using="sparse",
                                  filter=filters, limit=candidates)],
        query=models.FusionQuery(fusion=models.Fusion.RRF),
        query_filter=filters, limit=limit, with_payload=True,
    ).points


def document_conditions(issuer: str | None = None, scenario: str | None = None,
                        audience: str = "grand_public", focus: str | None = None) -> list:
    conditions = [filter_keyword("status", "unreviewed"),
                  models.FieldCondition(key="clinical_use", match=models.MatchValue(value=False))]
    if issuer:
        conditions.append(filter_keyword("issuer", issuer))
    if focus and not scenario:
        raise ValueError("Une catégorie de revue exige un scénario")
    if scenario:
        conditions += [filter_keyword("review_catalog", CATALOG_VERSION),
                       filter_keyword("review_keys", review_key(scenario, audience, focus))]
    return conditions


def search_documents(db: QdrantClient, vector: dict, issuer: str | None = None, limit: int = 5,
                     *, scenario: str | None = None, audience: str = "grand_public",
                     focus: str | None = None):
    """Recherche documentaire ; aucun repli vers le corpus non filtré."""
    return hybrid(db, KNOWLEDGE, vector,
                  conditions=document_conditions(issuer, scenario, audience, focus), limit=limit)


def document_records(db: QdrantClient, conditions: list):
    """Parcours paginé sans calcul de vecteurs."""
    offset = None
    while True:
        records, offset = db.scroll(KNOWLEDGE, scroll_filter=models.Filter(must=conditions),
                                    limit=128, offset=offset, with_payload=True, with_vectors=False)
        yield from records
        if offset is None:
            break


def enrich_documents(db: QdrantClient, *, ifrc_sha: str | None = None) -> dict:
    """Migration des métadonnées seulement ; les vecteurs et IDs restent intacts."""
    ensure_collection(db, KNOWLEDGE)
    groups = defaultdict(list)
    classified = 0
    total = 0
    for hit in document_records(db, document_conditions()):
        fields = catalog_fields(hit.payload, ifrc_sha)
        groups[json.dumps(fields, sort_keys=True)].append(hit.id)
        total += 1
        classified += bool(fields["review_keys"])
    for serialized, ids in groups.items():
        for start in range(0, len(ids), 128):
            db.set_payload(KNOWLEDGE, payload=json.loads(serialized),
                           points=ids[start:start + 128], wait=True)
    return {"documents": total, "candidats_pages": classified,
            "non_classes": total - classified, "catalogue": CATALOG_VERSION}


def pending_documents(db: QdrantClient, rows: list[dict]) -> list[dict]:
    """Reprise : seuls les IDs absents ou incohérents doivent être vectorisés."""
    pending = []
    for start in range(0, len(rows), 128):
        batch = rows[start:start + 128]
        found = db.retrieve(KNOWLEDGE, ids=[r["id"] for r in batch],
                            with_payload=True, with_vectors=True)
        by_id = {str(record.id): record for record in found}
        for row in batch:
            record = by_id.get(row["id"])
            expected = row["payload"]
            if record is None:
                pending.append(row)
                continue
            saved = record.payload or {}
            if saved.get("status") != "unreviewed" or saved.get("clinical_use") is not False:
                raise RuntimeError("Point inattendu dans le corpus documentaire ; intervention requise")
            vectors = record.vector
            same = all(saved.get(k) == expected.get(k) for k in
                       ("source_sha256", "source", "page", "issuer", "type", "chunk_number", "text"))
            if not (same and isinstance(vectors, dict) and
                    isinstance(vectors.get("dense"), list) and len(vectors["dense"]) == DENSE_SIZE
                    and vectors.get("sparse") is not None):
                pending.append(row)
    return pending



def protocol_candidates(db: QdrantClient, vector: dict, scenario: str, audience: str, limit: int = 5):
    """Candidats documentaires interdits : renvoie des IDs/version, jamais des gestes.
    Avant toute restitution, LangGraph devra charger et vérifier la fiche
    canonique validée (statut, version, intégrité, public et conditions).
    Aucun protocole n'est validé automatiquement pendant ce sprint.
    """
    if not scenario or not audience:
        raise ValueError("Scénario et public explicites requis")
    conditions = [filter_keyword("status", "validated"), filter_keyword("scenario", scenario),
                  filter_keyword("audience", audience)]
    hits = hybrid(db, PROTOCOLS, vector, conditions=conditions, limit=limit)
    return [{"fiche_id": h.payload["fiche_id"], "version": h.payload["version"]}
            for h in hits if h.payload and h.payload.get("fiche_id") and h.payload.get("version")]
