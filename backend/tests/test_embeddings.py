import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app.core.config import settings
from app.services.embeddings import EmbeddingError, OllamaEmbeddingProvider


def start_fake_ollama(vector_size: int, calls: list[dict]) -> HTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            calls.append({"path": self.path, "body": body})
            payload = {"embeddings": [[0.5] * vector_size for _ in body["input"]]}
            data = json.dumps(payload).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def test_embed_batches_requests_and_keeps_order():
    calls: list[dict] = []
    server = start_fake_ollama(settings.embedding_dimension, calls)
    try:
        provider = OllamaEmbeddingProvider(
            base_url=f"http://127.0.0.1:{server.server_port}", model="bge-m3", batch_size=2
        )
        vectors = provider.embed(["a", "b", "c"])
    finally:
        server.shutdown()

    assert len(vectors) == 3
    assert [c["body"]["input"] for c in calls] == [["a", "b"], ["c"]]
    assert calls[0]["path"] == "/api/embed"
    assert calls[0]["body"]["model"] == "bge-m3"


def test_embed_rejects_wrong_dimension():
    server = start_fake_ollama(vector_size=3, calls=[])
    try:
        provider = OllamaEmbeddingProvider(base_url=f"http://127.0.0.1:{server.server_port}")
        with pytest.raises(EmbeddingError):
            provider.embed(["hola"])
    finally:
        server.shutdown()


def test_embed_wraps_connection_errors():
    provider = OllamaEmbeddingProvider(base_url="http://127.0.0.1:9", timeout=1)
    with pytest.raises(EmbeddingError):
        provider.embed(["hola"])
