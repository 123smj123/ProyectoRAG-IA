import hashlib
import uuid
from uuid import UUID

from fastapi import APIRouter, HTTPException, UploadFile, status

from app.api.deps import DbSession, Embedder
from app.core.config import UPLOAD_PATH, settings
from app.repositories import documents as repo
from app.schemas.documents import DocumentSummary, DocumentUploadResponse
from app.services.chunker import chunk_pages
from app.services.embeddings import EmbeddingError
from app.services.pdf_extractor import PdfExtractionError, extract_pages

router = APIRouter(prefix="/documents", tags=["documents"])

READ_BLOCK_SIZE = 1024 * 1024


@router.post("", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
def upload_document(
    file: UploadFile,
    db: DbSession,
    embedder: Embedder,
) -> DocumentUploadResponse:
    max_bytes = settings.max_upload_size_mb * 1024 * 1024

    data = bytearray()
    while chunk := file.file.read(READ_BLOCK_SIZE):
        data.extend(chunk)
        if len(data) > max_bytes:
            raise HTTPException(
                status.HTTP_413_CONTENT_TOO_LARGE,
                f"El archivo supera el máximo de {settings.max_upload_size_mb} MB.",
            )

    # Evitamos duplicados: el mismo PDF subido dos veces contaminaría la búsqueda
    file_hash = hashlib.sha256(data).hexdigest()
    existing = repo.find_processed_by_hash(db, file_hash)
    if existing is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Este documento ya está subido (id {existing.id}).",
        )

    # Validamos por contenido, no por extensión ni por Content-Type
    if not data.startswith(b"%PDF-"):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "El archivo no es un PDF.")

    # Primero validamos que el PDF se pueda leer; solo entonces lo guardamos
    try:
        pages = extract_pages(bytes(data))
    except PdfExtractionError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc

    chunks = chunk_pages(pages, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "El PDF no contiene texto extraíble (¿es un escaneo?).",
        )

    document_id = uuid.uuid4()
    stored_name = f"{document_id}.pdf"  # nombre aleatorio: nunca usamos el del cliente
    UPLOAD_PATH.mkdir(parents=True, exist_ok=True)
    (UPLOAD_PATH / stored_name).write_bytes(data)

    document = repo.create_document(
        db, document_id, file.filename or "document.pdf", stored_name, file_hash
    )
    try:
        vectors = embedder.embed([c.text for c in chunks])
        repo.save_chunks(
            db,
            document,
            [(c.index, c.page, c.text, v) for c, v in zip(chunks, vectors, strict=True)],
            embedder.model_name,
            page_count=len(pages),
        )
    except EmbeddingError as exc:
        repo.mark_failed(db, document, str(exc))
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc

    return DocumentUploadResponse(
        id=document.id,
        filename=document.filename,
        status=document.status,
        page_count=document.page_count,
        chunk_count=document.chunk_count,
    )


@router.get("", response_model=list[DocumentSummary])
def list_documents(db: DbSession) -> list[DocumentSummary]:
    return [
        DocumentSummary.model_validate(d, from_attributes=True) for d in repo.list_documents(db)
    ]


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: UUID, db: DbSession) -> None:
    document = repo.get_document(db, document_id)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Documento no encontrado.")
    stored_name = document.stored_filename
    repo.delete_document(db, document)
    (UPLOAD_PATH / stored_name).unlink(missing_ok=True)
