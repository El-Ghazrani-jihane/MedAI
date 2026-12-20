"""Embeddings BGE-M3 denses + lexicaux, localement (sans API cloud)."""
from __future__ import annotations

import os
from pathlib import Path

MODEL_ID = "BAAI/bge-m3"
DENSE_SIZE = 1024
MODEL_PATH = Path(os.getenv("BGE_MODEL_PATH", "/models/bge-m3"))


def download_model() -> None:
    # Cette commande est réservée au conteneur de téléchargement sans accès aux PDF.
    from huggingface_hub import snapshot_download

    snapshot_download(repo_id=MODEL_ID, local_dir=str(MODEL_PATH),
                      allow_patterns=["*.json", "*.model", "pytorch_model.bin",
                                      "sparse_linear.pt", "colbert_linear.pt"])
    print(f"Modèle installé dans {MODEL_PATH}")


class BGEEmbedder:
    def __init__(self):
        if not (MODEL_PATH / "sparse_linear.pt").is_file():
            raise RuntimeError("Modèle BGE-M3 absent : exécuter download-model avant index/search.")
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        from FlagEmbedding import BGEM3FlagModel

        # CPU par défaut pour Docker Desktop ; pas de float16 sur CPU.
        self.model = BGEM3FlagModel(str(MODEL_PATH), use_fp16=False, devices="cpu")

    def encode(self, texts: list[str]) -> list[dict]:
        # Un refus explicite est préféré à une troncature invisible.
        max_length = 4096
        if any(len(self.model.tokenizer.encode(t, add_special_tokens=True)) > max_length for t in texts):
            raise ValueError("Chunk trop long pour BGE-M3 ; revoir le découpage")
        result = self.model.encode(texts, batch_size=4, max_length=max_length,
                                   return_dense=True, return_sparse=True,
                                   return_colbert_vecs=False)
        vectors = []
        for dense, lexical in zip(result["dense_vecs"], result["lexical_weights"], strict=True):
            if len(dense) != DENSE_SIZE:
                raise ValueError("Dimension BGE-M3 inattendue")
            items = sorted((int(k), float(v)) for k, v in lexical.items() if float(v) > 0)
            vectors.append({"dense": [float(v) for v in dense],
                            "indices": [k for k, _ in items], "values": [v for _, v in items]})
        return vectors
