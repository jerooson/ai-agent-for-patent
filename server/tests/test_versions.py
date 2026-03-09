"""Tests for the document versioning endpoints."""


def test_list_versions_returns_initial_version(client):
    response = client.get("/document/1/versions")
    assert response.status_code == 200
    versions = response.json()
    assert len(versions) == 1
    assert versions[0]["version_number"] == 1
    assert versions[0]["label"] == "Initial version"


def test_list_versions_document_not_found(client):
    response = client.get("/document/999/versions")
    assert response.status_code == 404


def test_create_version_increments_version_number(client):
    content = "<html><body><p>New version content</p></body></html>"
    response = client.post("/document/1/versions", json={"content": content})
    assert response.status_code == 201
    data = response.json()
    assert data["version_number"] == 2
    assert data["content"] == content
    assert data["document_id"] == 1


def test_create_version_uses_provided_label(client):
    response = client.post(
        "/document/1/versions",
        json={"content": "<p>content</p>", "label": "My custom label"},
    )
    assert response.status_code == 201
    assert response.json()["label"] == "My custom label"


def test_create_version_auto_labels_when_no_label_provided(client):
    response = client.post("/document/1/versions", json={"content": "<p>content</p>"})
    assert response.status_code == 201
    assert response.json()["label"] == "Version 2"


def test_create_multiple_versions_sequential_numbering(client):
    client.post("/document/1/versions", json={"content": "<p>v2</p>"})
    client.post("/document/1/versions", json={"content": "<p>v3</p>"})

    response = client.get("/document/1/versions")
    version_numbers = [v["version_number"] for v in response.json()]
    assert version_numbers == [1, 2, 3]


def test_get_version_returns_correct_version(client):
    create_resp = client.post("/document/1/versions", json={"content": "<p>v2</p>"})
    version_id = create_resp.json()["id"]

    response = client.get(f"/document/1/versions/{version_id}")
    assert response.status_code == 200
    assert response.json()["content"] == "<p>v2</p>"


def test_get_version_not_found(client):
    response = client.get("/document/1/versions/9999")
    assert response.status_code == 404


def test_get_version_wrong_document(client):
    """A version belonging to document 1 should not be accessible via document 2."""
    list_resp = client.get("/document/1/versions")
    version_id = list_resp.json()[0]["id"]

    response = client.get(f"/document/2/versions/{version_id}")
    assert response.status_code == 404


def test_update_version_saves_new_content(client):
    list_resp = client.get("/document/1/versions")
    version_id = list_resp.json()[0]["id"]

    updated_content = "<html><body><p>Updated claim</p></body></html>"
    response = client.put(
        f"/document/1/versions/{version_id}",
        json={"content": updated_content},
    )
    assert response.status_code == 200
    assert response.json()["content"] == updated_content


def test_update_version_updates_label(client):
    list_resp = client.get("/document/1/versions")
    version_id = list_resp.json()[0]["id"]

    response = client.put(
        f"/document/1/versions/{version_id}",
        json={"content": "<p>content</p>", "label": "Revised"},
    )
    assert response.status_code == 200
    assert response.json()["label"] == "Revised"


def test_update_version_not_found(client):
    response = client.put(
        "/document/1/versions/9999",
        json={"content": "<p>nope</p>"},
    )
    assert response.status_code == 404


def test_update_version_does_not_create_new_version(client):
    """Saving to an existing version must not increment the version count."""
    list_resp = client.get("/document/1/versions")
    version_id = list_resp.json()[0]["id"]

    client.put(f"/document/1/versions/{version_id}", json={"content": "<p>edit</p>"})

    versions_after = client.get("/document/1/versions").json()
    assert len(versions_after) == 1


def test_versions_are_isolated_between_documents(client):
    client.post("/document/1/versions", json={"content": "<p>doc1 v2</p>"})

    doc1_versions = client.get("/document/1/versions").json()
    doc2_versions = client.get("/document/2/versions").json()

    assert len(doc1_versions) == 2
    assert len(doc2_versions) == 1
