from fastapi.testclient import TestClient

from tests.test_documents import make_pdf, upload


def test_search_returns_most_similar_chunk_first(client: TestClient):
    upload(client, make_pdf(["El seguro cubre los danos por granizo"]), "a.pdf")
    upload(client, make_pdf(["La receta lleva tomate y cebolla"]), "b.pdf")

    # El embedder falso es determinista: la misma frase da distancia ~0
    response = client.post(
        "/api/v1/search", json={"query": "El seguro cubre los danos por granizo", "top_k": 2}
    )

    assert response.status_code == 200
    results = response.json()["results"]
    assert len(results) == 2
    assert results[0]["filename"] == "a.pdf"
    assert results[0]["page"] == 1
    assert results[0]["distance"] < results[1]["distance"]


def test_search_rejects_empty_query(client: TestClient):
    response = client.post("/api/v1/search", json={"query": ""})
    assert response.status_code == 422


def test_search_ignores_failed_documents(client: TestClient):
    response = client.post("/api/v1/search", json={"query": "hola"})
    assert response.status_code == 200
    assert response.json()["results"] == []
