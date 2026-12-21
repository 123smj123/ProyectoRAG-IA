from fastapi import FastAPI

from app.api.routes import chat, documents, search

app = FastAPI(title="AI Document Assistant", version="0.1.0")
app.include_router(documents.router, prefix="/api/v1")
app.include_router(search.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
