"""Tests verifying genuine domain-specific RAG retrieval, citations, and no-result behavior."""
from fastapi.testclient import TestClient

from app.main import app


def test_rag_wheat_moisture_and_citations():
    with TestClient(app) as client:
        docs = client.get("/api/knowledge/documents")
        assert docs.status_code == 200
        assert len(docs.json()["documents"]) >= 5

        res = client.get("/api/knowledge/search?q=wheat+moisture+humidity+warehouse+weevil&crop=wheat")
        assert res.status_code == 200
        body = res.json()
        assert len(body["results"]) >= 1
        top = body["results"][0]
        assert "WDRA" in top["issuing_org"] or "FAO" in top["issuing_org"]
        assert top["source_url"].startswith("https://")
        assert top["page_ref"]
        assert top["similarity_score"] > 0.08


def test_rag_tomato_chilling_injury():
    with TestClient(app) as client:
        res = client.get("/api/knowledge/search?q=tomato+chilling+injury+temperature&crop=tomato")
        assert res.status_code == 200
        body = res.json()
        assert len(body["results"]) >= 1
        assert "chilling injury" in body["results"][0]["passage"].lower()


def test_rag_unrelated_query_returns_no_result():
    with TestClient(app) as client:
        res = client.get("/api/knowledge/search?q=quantum+teleportation+spaceship+engine")
        assert res.status_code == 200
        body = res.json()
        assert body["results"] == []
        assert "no supporting" in body["message"].lower()
