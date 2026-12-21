import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_chat_provider
from app.core.config import settings
from app.main import app
from app.services.chat import ChatError, OllamaChatProvider
from app.services.rag import NO_INFO_ANSWER
from tests.conftest import BrokenChat, FakeChat
from tests.test_documents import make_pdf, upload

TEXT = "El seguro cubre los danos por granizo"


def test_chat_answers_with_sources_and_context_in_prompt(client: TestClient, fake_chat: FakeChat):
    upload(client, make_pdf([TEXT]), "poliza.pdf")

    response = client.post("/api/v1/chat", json={"question": TEXT})

    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "Respuesta de prueba [1]"
    assert body["sources"][0]["filename"] == "poliza.pdf"
    assert body["sources"][0]["number"] == 1
    assert body["sources"][0]["page"] == 1
    system, user = fake_chat.calls[0]
    assert "EXCLUSIVAMENTE" in system
    assert TEXT in user
    assert "poliza.pdf, página 1" in user
    assert f"Pregunta: {TEXT}" in user


def test_chat_without_documents_does_not_call_the_model(client: TestClient, fake_chat: FakeChat):
    response = client.post("/api/v1/chat", json={"question": "¿Qué cubre el seguro?"})

    assert response.status_code == 200
    assert response.json() == {"answer": NO_INFO_ANSWER, "sources": []}
    assert fake_chat.calls == []


def test_chat_ignores_fragments_beyond_max_distance(
    client: TestClient, fake_chat: FakeChat, monkeypatch: pytest.MonkeyPatch
):
    upload(client, make_pdf([TEXT]))
    monkeypatch.setattr(settings, "max_distance", -1.0)

    response = client.post("/api/v1/chat", json={"question": TEXT})

    assert response.json()["answer"] == NO_INFO_ANSWER
    assert fake_chat.calls == []


def test_chat_model_failure_returns_502(client: TestClient):
    upload(client, make_pdf([TEXT]))
    app.dependency_overrides[get_chat_provider] = lambda: BrokenChat()

    response = client.post("/api/v1/chat", json={"question": TEXT})

    assert response.status_code == 502


def test_chat_rejects_empty_question(client: TestClient):
    assert client.post("/api/v1/chat", json={"question": ""}).status_code == 422


def start_fake_ollama(calls: list[dict], reply: dict) -> HTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            calls.append({"path": self.path, "body": body})
            data = json.dumps(reply).encode()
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


def test_ollama_chat_sends_messages_and_returns_content():
    calls: list[dict] = []
    server = start_fake_ollama(calls, {"message": {"role": "assistant", "content": " Hola "}})
    try:
        provider = OllamaChatProvider(
            base_url=f"http://127.0.0.1:{server.server_port}", model="llama3.1", temperature=0.1
        )
        answer = provider.generate("sistema", "usuario")
    finally:
        server.shutdown()

    assert answer == "Hola"
    body = calls[0]["body"]
    assert calls[0]["path"] == "/api/chat"
    assert body["model"] == "llama3.1"
    assert body["stream"] is False
    assert body["options"] == {"temperature": 0.1}
    assert body["messages"][0] == {"role": "system", "content": "sistema"}
    assert body["messages"][1] == {"role": "user", "content": "usuario"}


def test_ollama_chat_requires_a_model():
    with pytest.raises(ChatError):
        OllamaChatProvider(model="").generate("s", "u")


def test_ollama_chat_wraps_connection_errors():
    provider = OllamaChatProvider(base_url="http://127.0.0.1:9", model="x", timeout=1)
    with pytest.raises(ChatError):
        provider.generate("s", "u")
