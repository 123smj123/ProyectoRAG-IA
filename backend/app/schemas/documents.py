from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class PageText(BaseModel):
    page: int
    text: str


class Chunk(BaseModel):
    index: int
    page: int
    text: str


class DocumentUploadResponse(BaseModel):
    id: UUID
    filename: str
    status: str
    page_count: int
    chunk_count: int


class DocumentSummary(BaseModel):
    id: UUID
    filename: str
    status: str
    page_count: int
    chunk_count: int
    error_message: str | None
    created_at: datetime
