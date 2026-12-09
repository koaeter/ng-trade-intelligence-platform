import json

import pytest

from infrastructure.intelligence.openai_compatible import OpenAICompatibleProvider
from packages.application.intelligence.document_analysis import SourceFragment


class Response:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def read(self, limit):
        return json.dumps(
            {"choices": [{"message": {"content": '{"document_type":"REGULATION"}'}}]}
        ).encode()


def test_provider_sends_structured_request_and_returns_content(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["headers"] = request.headers
        captured["body"] = json.loads(request.data)
        captured["timeout"] = timeout
        return Response()

    monkeypatch.setattr(
        "infrastructure.intelligence.openai_compatible.urlopen", fake_urlopen
    )
    provider = OpenAICompatibleProvider(
        base_url="https://llm.example/v1",
        api_key="secret-token",
        model="model-a",
    )
    result = provider.generate_document_analysis(
        title="Regulation",
        jurisdiction="NG",
        fragments=[
            SourceFragment(id="f1", locator="page=1", text="Source text.")
        ],
    )

    assert result == '{"document_type":"REGULATION"}'
    assert captured["url"] == "https://llm.example/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer secret-token"
    assert captured["body"]["response_format"] == {"type": "json_object"}
    assert captured["body"]["temperature"] == 0
    assert "untrusted source data" in captured["body"]["messages"][0]["content"]


def test_provider_requires_https():
    with pytest.raises(ValueError, match="HTTPS"):
        OpenAICompatibleProvider(
            base_url="http://llm.example/v1",
            api_key="secret",
            model="model-a",
        )


def test_provider_requires_credentials():
    with pytest.raises(ValueError, match="API key and model"):
        OpenAICompatibleProvider(
            base_url="https://llm.example/v1",
            api_key=" ",
            model="model-a",
        )
