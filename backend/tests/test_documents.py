from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_embedder
from app.api.routes import documents
from app.main import app
from app.models import Document, DocumentChunk
from tests.conftest import BrokenEmbedder


def make_pdf(texts: list[str]) -> bytes:
    doc = pymupdf.open()
    for text in texts:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def upload(client: TestClient, content: bytes, name: str = "test.pdf"):
    return client.post("/api/v1/documents", files={"file": (name, content, "application/pdf")})


def test_upload_pdf_stores_document_and_chunks(client: TestClient, db: Session, tmp_path: Path):
    response = upload(client, make_pdf(["Hola mundo", "Segunda pagina"]))

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "processed"
    assert body["page_count"] == 2
    assert body["chunk_count"] == 2
    assert len(list(tmp_path.glob("*.pdf"))) == 1
    assert db.scalar(select(func.count()).select_from(DocumentChunk)) == 2
    chunk = db.scalars(select(DocumentChunk).order_by(DocumentChunk.chunk_index)).first()
    assert chunk.embedding_model == "fake-embedder"


def test_rejects_non_pdf(client: TestClient, db: Session, tmp_path: Path):
    response = upload(client, b"esto no es un pdf", "fake.pdf")

    assert response.status_code == 415
    assert list(tmp_path.iterdir()) == []
    assert db.scalar(select(func.count()).select_from(Document)) == 0


def test_rejects_too_large(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(documents.settings, "max_upload_size_mb", 1)

    response = upload(client, b"%PDF-" + b"0" * (1024 * 1024), "big.pdf")

    assert response.status_code == 413


def test_rejects_corrupt_pdf(client: TestClient, tmp_path: Path):
    response = upload(client, b"%PDF-1.4 esto esta roto", "roto.pdf")

    assert response.status_code == 422
    assert list(tmp_path.iterdir()) == []


def test_rejects_pdf_without_text(client: TestClient, tmp_path: Path):
    doc = pymupdf.open()
    doc.new_page()  # página en blanco
    response = upload(client, doc.tobytes())

    assert response.status_code == 422
    assert list(tmp_path.iterdir()) == []


def test_embedding_failure_marks_document_failed(client: TestClient, db: Session):
    app.dependency_overrides[get_embedder] = lambda: BrokenEmbedder()

    response = upload(client, make_pdf(["Hola mundo"]))

    assert response.status_code == 502
    document = db.scalars(select(Document)).one()
    assert document.status == "failed"
    assert db.scalar(select(func.count()).select_from(DocumentChunk)) == 0


def test_rejects_duplicate_pdf(client: TestClient, db: Session, tmp_path: Path):
    pdf = make_pdf(["Hola mundo"])
    assert upload(client, pdf).status_code == 201

    response = upload(client, pdf, "copia.pdf")

    assert response.status_code == 409
    assert db.scalar(select(func.count()).select_from(Document)) == 1
    assert len(list(tmp_path.glob("*.pdf"))) == 1


def test_list_documents_returns_newest_first(client: TestClient):
    upload(client, make_pdf(["Primero"]), "a.pdf")
    upload(client, make_pdf(["Segundo"]), "b.pdf")

    response = client.get("/api/v1/documents")

    assert response.status_code == 200
    body = response.json()
    assert [d["filename"] for d in body] == ["b.pdf", "a.pdf"]
    assert body[0]["status"] == "processed"
    assert body[0]["chunk_count"] == 1


def test_delete_document_removes_row_chunks_and_file(
    client: TestClient, db: Session, tmp_path: Path
):
    document_id = upload(client, make_pdf(["Hola mundo"])).json()["id"]
    assert len(list(tmp_path.glob("*.pdf"))) == 1

    response = client.delete(f"/api/v1/documents/{document_id}")

    assert response.status_code == 204
    assert db.scalar(select(func.count()).select_from(Document)) == 0
    assert db.scalar(select(func.count()).select_from(DocumentChunk)) == 0
    assert list(tmp_path.glob("*.pdf")) == []


def test_delete_unknown_document_returns_404(client: TestClient):
    response = client.delete("/api/v1/documents/00000000-0000-0000-0000-000000000000")

    assert response.status_code == 404
