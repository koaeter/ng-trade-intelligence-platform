"""Evidence-grounded document analysis contracts and orchestration."""
from dataclasses import dataclass
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class SourceFragment(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(min_length=1, max_length=256)
    locator: str = Field(min_length=1, max_length=1000)
    text: str = Field(min_length=1, max_length=20_000)


class DocumentAnalysisInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    document_id: str = Field(min_length=1, max_length=64)
    artifact_id: str = Field(min_length=1, max_length=64)
    artifact_sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    title: str = Field(min_length=1, max_length=500)
    jurisdiction: str = Field(min_length=1, max_length=128)
    fragments: list[SourceFragment] = Field(min_length=1, max_length=200)


class AnalysisCitation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    fragment_id: str = Field(min_length=1, max_length=256)
    quoted_text: str = Field(min_length=8, max_length=2000)
    source_locator: str | None = Field(default=None, max_length=1000)


class ProposedObligation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    description: str = Field(min_length=1, max_length=2000)
    actor: str | None = Field(default=None, max_length=300)
    action: str | None = Field(default=None, max_length=500)
    confidence: float = Field(ge=0.0, le=1.0)
    citations: list[AnalysisCitation] = Field(min_length=1, max_length=10)


class DocumentAnalysisDraft(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    document_type: str = Field(min_length=1, max_length=100)
    summary: str = Field(min_length=1, max_length=4000)
    topics: list[str] = Field(max_length=30)
    proposed_obligations: list[ProposedObligation] = Field(max_length=50)
    uncertainty_notes: list[str] = Field(max_length=30)


class DocumentAnalysisResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    document_id: str
    artifact_id: str
    artifact_sha256: str
    title: str
    jurisdiction: str
    provider: str
    model: str
    document_type: str
    summary: str
    topics: list[str]
    proposed_obligations: list[ProposedObligation]
    uncertainty_notes: list[str]
    review_required: bool = True
    authoritative: bool = False


class StructuredGenerationProvider(Protocol):
    provider_name: str
    model_name: str

    def generate_document_analysis(
        self, *, title: str, jurisdiction: str, fragments: list[SourceFragment]
    ) -> str: ...


@dataclass(frozen=True)
class DocumentAnalysisService:
    """Turns extracted source fragments into reviewable, source-linked AI suggestions."""

    provider: StructuredGenerationProvider
    max_input_characters: int = 80_000

    def analyze(self, source: DocumentAnalysisInput) -> DocumentAnalysisResult:
        if self.max_input_characters <= 0:
            raise ValueError("Maximum AI input size must be positive")
        if len({fragment.id for fragment in source.fragments}) != len(source.fragments):
            raise ValueError("Source fragment IDs must be unique")
        total = sum(len(fragment.text) for fragment in source.fragments)
        if total > self.max_input_characters:
            raise ValueError("Document exceeds configured AI input limit")

        raw = self.provider.generate_document_analysis(
            title=source.title,
            jurisdiction=source.jurisdiction,
            fragments=source.fragments,
        )
        try:
            draft = DocumentAnalysisDraft.model_validate_json(raw)
        except ValidationError as exc:
            raise ValueError("AI provider returned an invalid structured analysis") from exc

        fragments = {fragment.id: fragment for fragment in source.fragments}
        grounded_obligations: list[ProposedObligation] = []
        for obligation in draft.proposed_obligations:
            grounded_citations: list[AnalysisCitation] = []
            for citation in obligation.citations:
                fragment = fragments.get(citation.fragment_id)
                if fragment is None or citation.quoted_text not in fragment.text:
                    raise ValueError(
                        "AI analysis contains a citation that does not match source text"
                    )
                grounded_citations.append(
                    citation.model_copy(update={"source_locator": fragment.locator})
                )
            grounded_obligations.append(
                obligation.model_copy(update={"citations": grounded_citations})
            )

        return DocumentAnalysisResult(
            document_id=source.document_id,
            artifact_id=source.artifact_id,
            artifact_sha256=source.artifact_sha256.lower(),
            title=source.title,
            jurisdiction=source.jurisdiction,
            provider=self.provider.provider_name,
            model=self.provider.model_name,
            document_type=draft.document_type,
            summary=draft.summary,
            topics=draft.topics,
            proposed_obligations=grounded_obligations,
            uncertainty_notes=draft.uncertainty_notes,
        )
