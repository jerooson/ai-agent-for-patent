"""Tests for the core document endpoints."""


def test_get_document_returns_document(client):
    response = client.get("/document/1")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 1
    assert "<html" in data["content"]


def test_get_document_not_found(client):
    response = client.get("/document/999")
    assert response.status_code == 404


def test_save_document_updates_content(client):
    new_content = "<html><body><p>Updated content</p></body></html>"
    response = client.post("/save/1", json={"content": new_content})
    assert response.status_code == 200
    assert response.json()["content"] == new_content

    # Verify persisted
    get_response = client.get("/document/1")
    assert get_response.json()["content"] == new_content


def test_save_document_not_found(client):
    response = client.post("/save/999", json={"content": "irrelevant"})
    assert response.status_code == 404
