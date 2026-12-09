import json

import pytest

from packages.application.intelligence.document_analysis import (
    DocumentAnalysisInput,
    DocumentAnalysisService,
    SourceFragment,
)


class Provider:
    provider_name = "test-provider"
    model_name = "test-model"

    def __init__(self, payload):
        self.payload = payload
        self.received = None

    def generate_document_analysis(self, *, title, jurisdiction, fragments):
        self.received = (title, jurisdiction, fragments)
        return json.dumps(self.payload)


def source():
    return DocumentAnalysisInput(
        document_id="document-1",
        artifact_id="artifact-1",
        artifact_sha256="A" * 64,
        title="Export Regulation",
        jurisdiction="NG",
        fragments=[
            SourceFragment(
                id="fragment-1",
                locator="page=2",
                text="An exporter must obtain a certificate of origin before export.",
            )
        ],
    )


def draft():
    return {
        "document_type": "REGULATION",
        "summary": "The document describes an export certificate requirement.",
        "topics": ["certificate of origin", "export"],
        "proposed_obligations": [
            {
                "description": "Exporter must obtain a certificate of origin.",
                "actor": "exporter",
                "action": "obtain a certificate of origin",
                "confidence": 0.92,
                "citations": [
                    {
                        "fragment_id": "fragment-1",
                        "quoted_text": (
                            "An exporter must obtain a certificate of origin before export."
                        ),
                    }
                ],
            }
        ],
        "uncertainty_notes": [],
    }


def test_analysis_returns_provenance_linked_review_draft():
    provider = Provider(draft())
    result = DocumentAnalysisService(provider).analyze(source())

    assert result.document_id == "document-1"
    assert result.artifact_id == "artifact-1"
    assert result.artifact_sha256 == "a" * 64
    assert result.provider == "test-provider"
    assert result.model == "test-model"
    assert result.review_required is True
    assert result.authoritative is False
    assert result.proposed_obligations[0].citations[0].fragment_id == "fragment-1"
    assert result.proposed_obligations[0].citations[0].source_locator == "page=2"


def test_analysis_rejects_quote_not_found_in_source():
    payload = draft()
    payload["proposed_obligations"][0]["citations"][0]["quoted_text"] = (
        "An exporter must pay a tariff."
    )
    with pytest.raises(ValueError, match="does not match source"):
        DocumentAnalysisService(Provider(payload)).analyze(source())


def test_analysis_rejects_unknown_fragment_reference():
    payload = draft()
    payload["proposed_obligations"][0]["citations"][0]["fragment_id"] = "missing"
    with pytest.raises(ValueError, match="does not match source"):
        DocumentAnalysisService(Provider(payload)).analyze(source())


def test_analysis_rejects_malformed_provider_output():
    with pytest.raises(ValueError, match="invalid structured analysis"):
        DocumentAnalysisService(Provider({"summary": "missing required fields"})).analyze(source())


def test_analysis_rejects_duplicate_fragment_ids():
    value = source()
    duplicate = value.model_copy(
        update={"fragments": [value.fragments[0], value.fragments[0]]}
    )
    with pytest.raises(ValueError, match="must be unique"):
        DocumentAnalysisService(Provider(draft())).analyze(duplicate)


def test_analysis_enforces_input_character_limit():
    with pytest.raises(ValueError, match="input limit"):
        DocumentAnalysisService(Provider(draft()), max_input_characters=10).analyze(source())
