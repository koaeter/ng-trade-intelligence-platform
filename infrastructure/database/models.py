from datetime import date, datetime
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column
from infrastructure.database.base import Base


class ProductModel(Base):
    __tablename__ = "products"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)


class HSVersionModel(Base):
    __tablename__ = "hs_versions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)


class HSCodeModel(Base):
    __tablename__ = "hs_codes"
    version_id: Mapped[str] = mapped_column(String(64), ForeignKey("hs_versions.id"), primary_key=True)
    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    description: Mapped[str] = mapped_column(String(500), nullable=False)


class CountryModel(Base):
    __tablename__ = "countries"
    code: Mapped[str] = mapped_column(String(2), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)


class MarketModel(Base):
    __tablename__ = "markets"
    code: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    country_code: Mapped[str | None] = mapped_column(String(2), ForeignKey("countries.code"))


class ExportScenarioModel(Base):
    __tablename__ = "export_scenarios"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    product_id: Mapped[str] = mapped_column(String(64), ForeignKey("products.id"), nullable=False)
    hs_version_id: Mapped[str] = mapped_column(String(64), ForeignKey("hs_versions.id"), nullable=False)
    hs_code: Mapped[str] = mapped_column(String(32), nullable=False)
    origin_country_code: Mapped[str] = mapped_column(String(2), ForeignKey("countries.code"), nullable=False)
    destination_market_code: Mapped[str] = mapped_column(String(64), ForeignKey("markets.code"), nullable=False)
    scenario_date: Mapped[date] = mapped_column(Date, nullable=False)


class RequirementModel(Base):
    __tablename__ = "requirements"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date)
    scope_is_general: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class RequirementProductModel(Base):
    __tablename__ = "requirement_products"
    requirement_id: Mapped[str] = mapped_column(String(64), ForeignKey("requirements.id"), primary_key=True)
    product_id: Mapped[str] = mapped_column(String(64), ForeignKey("products.id"), primary_key=True)


class RequirementHSCodeModel(Base):
    __tablename__ = "requirement_hs_codes"
    requirement_id: Mapped[str] = mapped_column(String(64), ForeignKey("requirements.id"), primary_key=True)
    hs_version_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hs_code: Mapped[str] = mapped_column(String(32), primary_key=True)


class RequirementOriginCountryModel(Base):
    __tablename__ = "requirement_origin_countries"
    requirement_id: Mapped[str] = mapped_column(String(64), ForeignKey("requirements.id"), primary_key=True)
    country_code: Mapped[str] = mapped_column(String(2), ForeignKey("countries.code"), primary_key=True)


class RequirementDestinationMarketModel(Base):
    __tablename__ = "requirement_destination_markets"
    requirement_id: Mapped[str] = mapped_column(String(64), ForeignKey("requirements.id"), primary_key=True)
    market_code: Mapped[str] = mapped_column(String(64), ForeignKey("markets.code"), primary_key=True)


class AcquisitionEventModel(Base):
    __tablename__ = "acquisition_events"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(64), ForeignKey("sources.id"), nullable=False, index=True)
    endpoint_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("authority_endpoints.id"))
    requested_url: Mapped[str] = mapped_column(String(2000), nullable=False)
    retrieved_url: Mapped[str | None] = mapped_column(String(2000))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    http_status: Mapped[int | None] = mapped_column()
    content_type: Mapped[str | None] = mapped_column(String(255))
    content_length: Mapped[int | None] = mapped_column()
    response_sha256: Mapped[str | None] = mapped_column(String(64), index=True)
    user_agent: Mapped[str | None] = mapped_column(String(500))
    error_code: Mapped[str | None] = mapped_column(String(128))
    error_message: Mapped[str | None] = mapped_column(Text)
    artifact_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("source_artifacts.id"))


class RequirementEvidenceModel(Base):
    __tablename__ = "requirement_evidence"
    requirement_id: Mapped[str] = mapped_column(String(64), ForeignKey("requirements.id"), primary_key=True)
    evidence_id: Mapped[str] = mapped_column(String(64), ForeignKey("evidence.id"), primary_key=True)


class SourceModel(Base):
    __tablename__ = "sources"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    organization: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    jurisdiction: Mapped[str | None] = mapped_column(String(128))
    official_url: Mapped[str | None] = mapped_column(String(1000))
    endpoint_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("authority_endpoints.id"), index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="DISCOVERED")


class DocumentModel(Base):
    __tablename__ = "documents"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(64), ForeignKey("sources.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    document_type: Mapped[str] = mapped_column(String(64), nullable=False)
    publication_date: Mapped[date | None] = mapped_column(Date)
    effective_from: Mapped[date | None] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date)
    version_label: Mapped[str | None] = mapped_column(String(128))


class ProvisionModel(Base):
    __tablename__ = "provisions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    document_id: Mapped[str] = mapped_column(String(64), ForeignKey("documents.id"), nullable=False, index=True)
    locator: Mapped[str] = mapped_column(String(500), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    provision_type: Mapped[str] = mapped_column(String(64), nullable=False)
    candidate_id: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("provision_candidates.id", ondelete="RESTRICT"),
        unique=True,
    )


class EvidenceModel(Base):
    __tablename__ = "evidence"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    evidence_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_id: Mapped[str] = mapped_column(String(64), ForeignKey("sources.id"), nullable=False)
    locator: Mapped[str] = mapped_column(String(500), nullable=False)
    excerpt: Mapped[str] = mapped_column(String(4000), nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    document_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("documents.id"))
    provision_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("provisions.id"))


class DocumentVersionModel(Base):
    __tablename__ = "document_versions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    document_id: Mapped[str] = mapped_column(String(64), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    version_label: Mapped[str | None] = mapped_column(String(128))
    publication_date: Mapped[date | None] = mapped_column(Date)
    effective_from: Mapped[date | None] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date)
    revision_reference: Mapped[str | None] = mapped_column(String(255))


class DocumentRelationshipModel(Base):
    __tablename__ = "document_relationships"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    relationship_type: Mapped[str] = mapped_column(String(32), nullable=False)
    from_version_id: Mapped[str] = mapped_column(String(64), ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    to_version_id: Mapped[str] = mapped_column(String(64), ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    evidence_reference: Mapped[str | None] = mapped_column(String(1000))
    note: Mapped[str | None] = mapped_column(String(2000))


class SourceArtifactModel(Base):
    __tablename__ = "source_artifacts"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(64), ForeignKey("sources.id"), nullable=False, index=True)
    document_id: Mapped[str] = mapped_column(String(64), ForeignKey("documents.id"), nullable=False, index=True)
    document_version_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("document_versions.id"), nullable=True, index=True)
    acquisition_event_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("acquisition_events.id"), index=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(1000), nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    acquired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(255))
    original_filename: Mapped[str | None] = mapped_column(String(500))
    processing_state: Mapped[str] = mapped_column(String(32), nullable=False, default="ACQUIRED")


class ExtractedTextModel(Base):
    __tablename__ = "extracted_texts"
    artifact_id: Mapped[str] = mapped_column(String(64), ForeignKey("source_artifacts.id", ondelete="CASCADE"), primary_key=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    extractor: Mapped[str] = mapped_column(String(128), nullable=False)
    extractor_version: Mapped[str] = mapped_column(String(64), nullable=False)
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ocr_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class ApplicabilityEvaluationModel(Base):
    __tablename__ = "applicability_evaluations"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    scenario_id: Mapped[str] = mapped_column(String(64), ForeignKey("export_scenarios.id"), nullable=False, index=True)
    requirement_id: Mapped[str] = mapped_column(String(64), ForeignKey("requirements.id"), nullable=False, index=True)
    result: Mapped[str] = mapped_column(String(32), nullable=False)
    rule_set_version: Mapped[str] = mapped_column(String(64), nullable=False)


class ExtractionRunModel(Base):
    __tablename__ = "extraction_runs"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    artifact_id: Mapped[str] = mapped_column(String(64), ForeignKey("source_artifacts.id", ondelete="CASCADE"), nullable=False, index=True)
    document_version_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("document_versions.id"), index=True)
    input_checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    extractor: Mapped[str] = mapped_column(String(128), nullable=False)
    extractor_version: Mapped[str] = mapped_column(String(64), nullable=False)
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ocr_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class ExtractionComparisonModel(Base):
    __tablename__ = "extraction_comparisons"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    baseline_extraction_id: Mapped[str] = mapped_column(String(64), ForeignKey("extraction_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    candidate_extraction_id: Mapped[str] = mapped_column(String(64), ForeignKey("extraction_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    baseline_input_checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    candidate_input_checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    baseline_output_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    candidate_output_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    result: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    compared_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ExtractionSegmentModel(Base):
    __tablename__ = "extraction_segments"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    artifact_id: Mapped[str] = mapped_column(String(64), ForeignKey("source_artifacts.id", ondelete="CASCADE"), nullable=False, index=True)
    extraction_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("extraction_runs.id", ondelete="CASCADE"), index=True)
    sequence: Mapped[int] = mapped_column(nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    page_number: Mapped[int | None] = mapped_column(nullable=True, index=True)
    section: Mapped[str | None] = mapped_column(String(1000))
    source_start: Mapped[int | None] = mapped_column(nullable=True)
    source_end: Mapped[int | None] = mapped_column(nullable=True)
    locator: Mapped[str | None] = mapped_column(String(1000))


class ProvisionCandidateModel(Base):
    __tablename__ = "provision_candidates"
    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "extraction_segment_id",
            "source_start",
            "source_end",
            name="uq_provision_candidates_document_segment_span",
        ),
        CheckConstraint(
            "(source_start IS NULL AND source_end IS NULL) OR "
            "(source_start IS NOT NULL AND source_end IS NOT NULL "
            "AND source_start >= 0 AND source_end > source_start)",
            name="ck_provision_candidate_source_span",
        ),
    )
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    document_id: Mapped[str] = mapped_column(String(64), ForeignKey("documents.id"), nullable=False, index=True)
    artifact_id: Mapped[str] = mapped_column(String(64), ForeignKey("source_artifacts.id", ondelete="CASCADE"), nullable=False, index=True)
    extraction_segment_id: Mapped[str] = mapped_column(String(64), ForeignKey("extraction_segments.id", ondelete="CASCADE"), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    locator: Mapped[str] = mapped_column(String(1000), nullable=False)
    source_start: Mapped[int | None] = mapped_column(Integer)
    source_end: Mapped[int | None] = mapped_column(Integer)
    candidate_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)

 
class ProvisionCandidateReviewModel(Base):
    __tablename__ = "provision_candidate_reviews"
    __table_args__ = (
        CheckConstraint(
            "decision IN ('REVIEWED', 'ACCEPTED', 'REJECTED')",
            name="ck_provision_candidate_review_decision",
        ),
        CheckConstraint(
            "length(trim(reviewer_reference)) > 0",
            name="ck_provision_candidate_review_reviewer",
        ),
    )
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    candidate_id: Mapped[str] = mapped_column(String(64), ForeignKey("provision_candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_reference: Mapped[str] = mapped_column(String(255), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

 
class RequirementCandidateModel(Base):
    __tablename__ = "requirement_candidates"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    provision_id: Mapped[str] = mapped_column(String(64), ForeignKey("provisions.id"), nullable=False, index=True, unique=True)
    document_id: Mapped[str] = mapped_column(String(64), ForeignKey("documents.id"), nullable=False, index=True)
    proposed_name: Mapped[str] = mapped_column(String(255), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)

 
class RequirementScopeCandidateModel(Base):
    __tablename__ = "requirement_scope_candidates"
    candidate_id: Mapped[str] = mapped_column(String(64), ForeignKey("requirement_candidates.id", ondelete="CASCADE"), primary_key=True)
    product_ids: Mapped[list] = mapped_column(JSON, nullable=False)
    hs_codes: Mapped[list] = mapped_column(JSON, nullable=False)
    origin_country_codes: Mapped[list] = mapped_column(JSON, nullable=False)
    destination_market_codes: Mapped[list] = mapped_column(JSON, nullable=False)
    effective_from: Mapped[date | None] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date)
    conditions: Mapped[list] = mapped_column(JSON, nullable=False)
    scope_is_general: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

 
class RequirementCandidateReviewModel(Base):
    __tablename__ = "requirement_candidate_reviews"
    __table_args__ = (
        CheckConstraint(
            "decision IS NULL OR decision IN ('REVIEWED', 'REJECTED')",
            name="ck_requirement_candidate_review_decision",
        ),
    )
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    candidate_id: Mapped[str] = mapped_column(String(64), ForeignKey("requirement_candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_reference: Mapped[str] = mapped_column(String(255), nullable=False)
    scope_reviewed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    decision: Mapped[str | None] = mapped_column(String(32))
    scope_is_general: Mapped[bool | None] = mapped_column(Boolean)
    conditions_reviewed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

 
class RequirementConditionCandidateModel(Base):
    __tablename__ = "requirement_condition_candidates"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    candidate_id: Mapped[str] = mapped_column(String(64), ForeignKey("requirement_candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    field: Mapped[str] = mapped_column(String(64), nullable=False)
    operator: Mapped[str] = mapped_column(String(64), nullable=False)
    value: Mapped[str | None] = mapped_column(Text)

 
class RequirementRuleNodeModel(Base):
    __tablename__ = "requirement_rule_nodes"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    requirement_id: Mapped[str] = mapped_column(String(64), ForeignKey("requirements.id", ondelete="CASCADE"), nullable=False, index=True)
    requirement_revision_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("requirement_revisions.id"), nullable=True, index=True)
    parent_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("requirement_rule_nodes.id", ondelete="CASCADE"), nullable=True, index=True)
    sequence: Mapped[int] = mapped_column(nullable=False)
    node_type: Mapped[str] = mapped_column(String(32), nullable=False)
    group_operator: Mapped[str | None] = mapped_column(String(16))
    field: Mapped[str | None] = mapped_column(String(64))
    operator: Mapped[str | None] = mapped_column(String(64))
    value: Mapped[str | None] = mapped_column(Text)

 
class ApplicabilityEvaluationTraceModel(Base):
    __tablename__ = "applicability_evaluation_traces"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    scenario_id: Mapped[str] = mapped_column(String(64), ForeignKey("export_scenarios.id"), nullable=False, index=True)
    requirement_id: Mapped[str] = mapped_column(String(64), ForeignKey("requirements.id"), nullable=False, index=True)
    rule_set_version: Mapped[str] = mapped_column(String(64), nullable=False)
    rule_set_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("rule_set_versions.id"))
    requirement_revision_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("requirement_revisions.id"))
    scenario_date: Mapped[date] = mapped_column(Date, nullable=False)
    temporal_result: Mapped[str] = mapped_column(String(16), nullable=False)
    scope_result: Mapped[str] = mapped_column(String(16), nullable=False)
    condition_result: Mapped[str] = mapped_column(String(16), nullable=False)
    evidence_result: Mapped[str] = mapped_column(String(32), nullable=False)
    final_result: Mapped[str] = mapped_column(String(32), nullable=False)

 
class RuleSetAuditEventModel(Base):
    """Append-only record of an administrative rule-set lifecycle operation."""

    __tablename__ = "rule_set_audit_events"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    actor_subject: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    target_rule_set_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("rule_set_versions.id"), nullable=True, index=True
    )
    outcome: Mapped[str] = mapped_column(String(16), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    detail: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint(
            "action IN ('draft.create', 'validate', 'publish', 'activate', 'retire')",
            name="ck_rule_set_audit_action",
        ),
        CheckConstraint(
            "outcome IN ('SUCCEEDED', 'FAILED')",
            name="ck_rule_set_audit_outcome",
        ),
    )


class RuleSetVersionModel(Base):
    __tablename__ = "rule_set_versions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    version: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        Index(
            "uq_rule_set_versions_single_active",
            "status",
            unique=True,
            postgresql_where=text("status = 'ACTIVE'"),
            sqlite_where=text("status = 'ACTIVE'"),
        ),
    )

 
class RuleSetRequirementMembershipModel(Base):
    __tablename__ = "rule_set_requirement_memberships"
    rule_set_id: Mapped[str] = mapped_column(String(64), ForeignKey("rule_set_versions.id", ondelete="CASCADE"), primary_key=True)
    requirement_id: Mapped[str] = mapped_column(String(64), ForeignKey("requirements.id"), primary_key=True)
    requirement_revision: Mapped[str] = mapped_column(String(64), nullable=False)

 
class RequirementRevisionModel(Base):
    __tablename__ = "requirement_revisions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    requirement_id: Mapped[str] = mapped_column(String(64), ForeignKey("requirements.id"), nullable=False, index=True)
    revision: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date)
    product_ids: Mapped[list] = mapped_column(JSON, nullable=False)
    hs_codes: Mapped[list] = mapped_column(JSON, nullable=False)
    origin_country_codes: Mapped[list] = mapped_column(JSON, nullable=False)
    destination_market_codes: Mapped[list] = mapped_column(JSON, nullable=False)
    evidence_ids: Mapped[list] = mapped_column(JSON, nullable=False)
    scope_is_general: Mapped[bool] = mapped_column(Boolean, nullable=False)


class ExtractionDiffModel(Base):
    __tablename__ = "extraction_diffs"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    comparison_id: Mapped[str] = mapped_column(String(64), ForeignKey("extraction_comparisons.id", ondelete="CASCADE"), nullable=False, index=True)
    baseline_extraction_id: Mapped[str] = mapped_column(String(64), ForeignKey("extraction_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    candidate_extraction_id: Mapped[str] = mapped_column(String(64), ForeignKey("extraction_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    entry_count: Mapped[int] = mapped_column(nullable=False)
    unchanged_count: Mapped[int] = mapped_column(nullable=False)
    added_count: Mapped[int] = mapped_column(nullable=False)
    removed_count: Mapped[int] = mapped_column(nullable=False)
    modified_count: Mapped[int] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ExtractionDiffEntryModel(Base):
    __tablename__ = "extraction_diff_entries"
    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    diff_id: Mapped[str] = mapped_column(String(64), ForeignKey("extraction_diffs.id", ondelete="CASCADE"), nullable=False, index=True)
    entry_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    ordinal: Mapped[int] = mapped_column(nullable=False)
    baseline_segment_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("extraction_segments.id", ondelete="SET NULL"), index=True)
    candidate_segment_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("extraction_segments.id", ondelete="SET NULL"), index=True)
    baseline_sequence: Mapped[int | None] = mapped_column()
    candidate_sequence: Mapped[int | None] = mapped_column()
    baseline_text_sha256: Mapped[str | None] = mapped_column(String(64))
    candidate_text_sha256: Mapped[str | None] = mapped_column(String(64))
    baseline_page_number: Mapped[int | None] = mapped_column()
    candidate_page_number: Mapped[int | None] = mapped_column()
    baseline_section: Mapped[str | None] = mapped_column(String(1000))
    candidate_section: Mapped[str | None] = mapped_column(String(1000))
    baseline_source_start: Mapped[int | None] = mapped_column()
    baseline_source_end: Mapped[int | None] = mapped_column()
    candidate_source_start: Mapped[int | None] = mapped_column()
    candidate_source_end: Mapped[int | None] = mapped_column()
    baseline_locator: Mapped[str | None] = mapped_column(String(1000))
    candidate_locator: Mapped[str | None] = mapped_column(String(1000))
