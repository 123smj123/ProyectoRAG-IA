from typing import Protocol

import httpx

from app.core.config import settings


class ChatError(Exception):
    pass


class ChatProvider(Protocol):
    model_name: str

    def generate(self, system: str, user: str) -> str: ...


class OllamaChatProvider:
    """Genera respuestas con un modelo de chat de Ollama (POST /api/chat)."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        temperature: float | None = None,
        timeout: float | None = None,
    ) -> None:
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model_name = model if model is not None else settings.ollama_chat_model
        self.temperature = settings.chat_temperature if temperature is None else temperature
        self.timeout = timeout or settings.chat_timeout

    def generate(self, system: str, user: str) -> str:
        if not self.model_name:
            raise ChatError("No hay modelo de chat configurado (OLLAMA_CHAT_MODEL).")
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "options": {"temperature": self.temperature},
        }
        try:
            with httpx.Client(base_url=self.base_url, timeout=self.timeout) as client:
                response = client.post("/api/chat", json=payload)
                response.raise_for_status()
                answer = response.json()["message"]["content"]
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            raise ChatError("No se pudo generar la respuesta con el modelo de chat.") from exc

        answer = answer.strip()
        if not answer:
            raise ChatError("El modelo de chat devolvió una respuesta vacía.")
        return answer
