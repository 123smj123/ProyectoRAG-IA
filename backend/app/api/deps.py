from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.embeddings import EmbeddingProvider, OllamaEmbeddingProvider


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


def get_embedder() -> EmbeddingProvider:
    return OllamaEmbeddingProvider()


DbSession = Annotated[Session, Depends(get_db)]
Embedder = Annotated[EmbeddingProvider, Depends(get_embedder)]
