from typing import Protocol

import httpx

from app.core.config import settings


class EmbeddingError(Exception):
    pass


class EmbeddingProvider(Protocol):
    model_name: str

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class OllamaEmbeddingProvider:
    """Genera embeddings llamando a Ollama (POST /api/embed)."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        batch_size: int | None = None,
        timeout: float = 120.0,
    ) -> None:
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model_name = model or settings.ollama_embedding_model
        self.batch_size = batch_size or settings.embedding_batch_size
        self.timeout = timeout

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        try:
            with httpx.Client(base_url=self.base_url, timeout=self.timeout) as client:
                for start in range(0, len(texts), self.batch_size):
                    batch = texts[start : start + self.batch_size]
                    response = client.post(
                        "/api/embed", json={"model": self.model_name, "input": batch}
                    )
                    response.raise_for_status()
                    vectors.extend(response.json()["embeddings"])
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise EmbeddingError("No se pudieron generar los embeddings.") from exc

        if len(vectors) != len(texts):
            raise EmbeddingError("Ollama devolvió un número inesperado de embeddings.")
        if any(len(v) != settings.embedding_dimension for v in vectors):
            raise EmbeddingError(
                f"Dimensión inesperada: se esperaban {settings.embedding_dimension} valores."
            )
        return vectors
