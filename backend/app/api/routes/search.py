from fastapi import APIRouter, HTTPException, status

from app.api.deps import DbSession, Embedder
from app.core.config import settings
from app.repositories import documents as repo
from app.schemas.search import SearchRequest, SearchResponse, SearchResult
from app.services.embeddings import EmbeddingError

router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=SearchResponse)
def search(
    body: SearchRequest,
    db: DbSession,
    embedder: Embedder,
) -> SearchResponse:
    try:
        query_vector = embedder.embed([body.query])[0]
    except EmbeddingError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc

    hits = repo.search_similar(db, query_vector, body.top_k or settings.retrieval_top_k)
    return SearchResponse(
        results=[
            SearchResult(
                chunk_id=h.chunk_id,
                document_id=h.document_id,
                filename=h.filename,
                page=h.page_number,
                distance=h.distance,
                text=h.content,
            )
            for h in hits
        ]
    )
