from fastapi import APIRouter, HTTPException, status

from app.api.deps import ChatModel, DbSession, Embedder
from app.core.config import settings
from app.repositories import documents as repo
from app.schemas.chat import ChatRequest, ChatResponse, ChatSource
from app.services.chat import ChatError
from app.services.embeddings import EmbeddingError
from app.services.rag import NO_INFO_ANSWER, SYSTEM_PROMPT, build_user_prompt

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(
    body: ChatRequest,
    db: DbSession,
    embedder: Embedder,
    llm: ChatModel,
) -> ChatResponse:
    try:
        query_vector = embedder.embed([body.question])[0]
    except EmbeddingError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc

    hits = repo.search_similar(db, query_vector, body.top_k or settings.retrieval_top_k)
    relevant = [hit for hit in hits if hit.distance <= settings.max_distance]

    # Sin contexto relevante no llamamos al modelo: así no puede inventar la respuesta
    if not relevant:
        return ChatResponse(answer=NO_INFO_ANSWER, sources=[])

    try:
        answer = llm.generate(SYSTEM_PROMPT, build_user_prompt(body.question, relevant))
    except ChatError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc

    return ChatResponse(
        answer=answer,
        sources=[
            ChatSource(
                number=number,
                chunk_id=hit.chunk_id,
                document_id=hit.document_id,
                filename=hit.filename,
                page=hit.page_number,
                distance=hit.distance,
                text=hit.content,
            )
            for number, hit in enumerate(relevant, start=1)
        ],
    )
