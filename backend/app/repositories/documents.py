import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Document, DocumentChunk


@dataclass
class SearchHit:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    filename: str
    page_number: int
    content: str
    distance: float


def find_processed_by_hash(db: Session, file_hash: str) -> Document | None:
    return db.scalars(
        select(Document).where(Document.file_hash == file_hash, Document.status == "processed")
    ).first()


def list_documents(db: Session) -> list[Document]:
    return list(db.scalars(select(Document).order_by(Document.created_at.desc())))


def get_document(db: Session, document_id: uuid.UUID) -> Document | None:
    return db.get(Document, document_id)


def delete_document(db: Session, document: Document) -> None:
    db.delete(document)  # los chunks se borran por ON DELETE CASCADE
    db.commit()


def create_document(
    db: Session, document_id: uuid.UUID, filename: str, stored: str, file_hash: str
) -> Document:
    document = Document(
        id=document_id, filename=filename, stored_filename=stored, file_hash=file_hash
    )
    db.add(document)
    db.commit()
    return document


def save_chunks(
    db: Session,
    document: Document,
    items: list[tuple[int, int, str, list[float]]],
    model_name: str,
    page_count: int,
) -> None:
    """items: (chunk_index, page_number, content, embedding). Todo en una transacción."""
    db.add_all(
        DocumentChunk(
            document_id=document.id,
            chunk_index=index,
            page_number=page,
            content=content,
            embedding=embedding,
            embedding_model=model_name,
        )
        for index, page, content, embedding in items
    )
    document.page_count = page_count
    document.chunk_count = len(items)
    document.status = "processed"
    db.commit()


def mark_failed(db: Session, document: Document, message: str) -> None:
    db.rollback()
    document.status = "failed"
    document.error_message = message
    db.commit()


def search_similar(db: Session, query_embedding: list[float], top_k: int) -> list[SearchHit]:
    distance = DocumentChunk.embedding.cosine_distance(query_embedding)
    rows = db.execute(
        select(DocumentChunk, Document.filename, distance.label("distance"))
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(Document.status == "processed")
        .order_by(distance)
        .limit(top_k)
    ).all()
    return [
        SearchHit(
            chunk_id=chunk.id,
            document_id=chunk.document_id,
            filename=filename,
            page_number=chunk.page_number,
            content=chunk.content,
            distance=float(dist),
        )
        for chunk, filename, dist in rows
    ]
