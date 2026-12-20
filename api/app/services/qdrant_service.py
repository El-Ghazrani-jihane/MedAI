"""Interface Qdrant partagée ; documents de référence != protocoles validés."""
import os

from qdrant_client import QdrantClient, models

from app.services.embedding_service import DENSE_SIZE

KNOWLEDGE = os.getenv("QDRANT_KNOWLEDGE_COLLECTION", "medai_knowledge_v1")
PROTOCOLS = os.getenv("QDRANT_PROTOCOL_COLLECTION", "medai_protocols_v1")
if KNOWLEDGE == PROTOCOLS:
    raise RuntimeError("Les collections documentaires et validées doivent être distinctes")


def client(url: str | None = None) -> QdrantClient:
    return QdrantClient(url=url or os.getenv("QDRANT_URL", "http://qdrant:6333"), timeout=60)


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
    for field in ("status", "issuer", "source_sha256", "scenario", "audience"):
        db.create_payload_index(name, field, models.PayloadSchemaType.KEYWORD, wait=True)


def sparse(v: dict) -> models.SparseVector:
    return models.SparseVector(indices=v["indices"], values=v["values"])


def upsert_documents(db: QdrantClient, rows: list[dict], vectors: list[dict]) -> None:
    points = []
    for row, vector in zip(rows, vectors, strict=True):
        payload = row["payload"]
        if payload.get("status") != "unreviewed" or payload.get("clinical_use") is not False:
            raise ValueError("Le corpus documentaire contient uniquement des blocs non validés")
        points.append(models.PointStruct(id=row["id"], vector={"dense": vector["dense"],
                                         "sparse": sparse(vector)}, payload=payload))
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


def search_documents(db: QdrantClient, vector: dict, issuer: str | None = None, limit: int = 5):
    """Réservé à l'indexation, la revue et aux tests documentaires."""
    conditions = [filter_keyword("status", "unreviewed")]
    if issuer:
        conditions.append(filter_keyword("issuer", issuer))
    return hybrid(db, KNOWLEDGE, vector, conditions=conditions, limit=limit)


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
