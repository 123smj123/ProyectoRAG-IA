import hashlib
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app import models  # noqa: F401  (registra las tablas)
from app.api.deps import get_chat_provider, get_db, get_embedder
from app.core.config import settings
from app.db.base import Base
from app.main import app
from app.services.chat import ChatError
from app.services.embeddings import EmbeddingError

TEST_DB_URL = make_url(settings.database_url).set(database="assistant_test")


class FakeEmbedder:
    """Vectores deterministas: mismo texto -> mismo vector. No necesita Ollama."""

    model_name = "fake-embedder"

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for t in texts:
            digest = hashlib.sha256(t.encode()).digest()
            raw = [
                digest[i % len(digest)] / 255 + 0.01 for i in range(settings.embedding_dimension)
            ]
            vectors.append(raw)
        return vectors


class BrokenEmbedder:
    model_name = "broken"

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise EmbeddingError("Ollama no disponible")


class FakeChat:
    """Modelo de chat falso: guarda los prompts recibidos y devuelve una respuesta fija."""

    model_name = "fake-chat"

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def generate(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        return "Respuesta de prueba [1]"


class BrokenChat:
    model_name = "broken-chat"

    def generate(self, system: str, user: str) -> str:
        raise ChatError("Modelo no disponible")


@pytest.fixture(scope="session")
def engine():
    engine = create_engine(TEST_DB_URL)
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine) -> Iterator[Session]:
    with sessionmaker(bind=engine, expire_on_commit=False)() as session:
        yield session
        session.rollback()
        for table in reversed(Base.metadata.sorted_tables):
            session.execute(table.delete())
        session.commit()


@pytest.fixture
def fake_chat() -> FakeChat:
    return FakeChat()


@pytest.fixture
def client(
    db: Session, tmp_path, monkeypatch: pytest.MonkeyPatch, fake_chat: FakeChat
) -> Iterator[TestClient]:
    from app.api.routes import documents

    monkeypatch.setattr(documents, "UPLOAD_PATH", tmp_path)
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_embedder] = lambda: FakeEmbedder()
    app.dependency_overrides[get_chat_provider] = lambda: fake_chat
    yield TestClient(app)
    app.dependency_overrides.clear()
