"""Tests for the AI document editing endpoint."""
from unittest.mock import MagicMock, patch


SAMPLE_HTML = "<html><body><h1>Claims</h1><p>1. A device.</p><p>2. The device of claim 1.</p></body></html>"


def _mock_openai_response(content: str):
    """Build a minimal mock that matches the OpenAI response shape."""
    message = MagicMock()
    message.content = content
    choice = MagicMock()
    choice.message = message
    response = MagicMock()
    response.choices = [choice]
    return response


def test_ai_edit_applies_instruction(client, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    expected_html = "<html><body><h1>Claims</h1><p>1. A <strong>device</strong>.</p><p>2. The device of claim 1.</p></body></html>"

    with patch("app.__main__.OpenAI") as MockOpenAI:
        MockOpenAI.return_value.chat.completions.create.return_value = (
            _mock_openai_response(expected_html)
        )
        response = client.post(
            "/ai/edit",
            json={"document_html": SAMPLE_HTML, "instruction": "Make claim 1 bold"},
        )

    assert response.status_code == 200
    assert response.json()["updated_html"] == expected_html


def test_ai_edit_strips_markdown_fences(client, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    html_with_fences = f"```html\n{SAMPLE_HTML}\n```"

    with patch("app.__main__.OpenAI") as MockOpenAI:
        MockOpenAI.return_value.chat.completions.create.return_value = (
            _mock_openai_response(html_with_fences)
        )
        response = client.post(
            "/ai/edit",
            json={"document_html": SAMPLE_HTML, "instruction": "Do nothing"},
        )

    assert response.status_code == 200
    assert response.json()["updated_html"] == SAMPLE_HTML


def test_ai_edit_passes_context_file_to_openai(client, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    with patch("app.__main__.OpenAI") as MockOpenAI:
        mock_create = MockOpenAI.return_value.chat.completions.create
        mock_create.return_value = _mock_openai_response(SAMPLE_HTML)

        client.post(
            "/ai/edit",
            json={
                "document_html": SAMPLE_HTML,
                "instruction": "Write a background section",
                "context_file": "Prior art: existing glass-based devices...",
            },
        )

        call_kwargs = mock_create.call_args
        user_message = call_kwargs[1]["messages"][1]["content"]
        assert "Prior art" in user_message
        assert "context_file" not in user_message  # raw field name shouldn't leak


def test_ai_edit_missing_api_key_returns_500(client, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    response = client.post(
        "/ai/edit",
        json={"document_html": SAMPLE_HTML, "instruction": "Make claim 1 bold"},
    )
    assert response.status_code == 500
