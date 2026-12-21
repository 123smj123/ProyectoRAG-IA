from uuid import UUID

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    top_k: int | None = Field(default=None, ge=1, le=20)


class ChatSource(BaseModel):
    number: int
    chunk_id: UUID
    document_id: UUID
    filename: str
    page: int
    distance: float
    text: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[ChatSource]
