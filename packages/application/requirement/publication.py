from dataclasses import dataclass
from datetime import date
from uuid import uuid4

from packages.application.catalog.repositories import (
    CountryRepository,
    HSCodeRepository,
    MarketRepository,
    ProductRepository,
)
from packages.application.requirement.candidate_repositories import (
    RequirementCandidateRepository,
)
from packages.application.requirement.review_repositories import (
    RequirementCandidateReviewRepository,
)
from packages.application.requirement.scope_candidate_repositories import (
    RequirementScopeCandidateRepository,
)
from packages.application.scenarios.repositories import (
    EvidenceRepository,
    RequirementRepository,
)
from packages.domain.requirement.candidates import RequirementCandidateStatus
from packages.domain.requirement.models import Requirement


@dataclass(frozen=True)
class RequirementPublicationDecision:
    candidate_id: str
    reviewer_reference: str
    effective_from: date
    effective_to: date | None
    evidence_ids: tuple[str, ...]
    scope_reviewed: bool = False
    general_scope_confirmed: bool = False


class RequirementPublicationService:
    """Promote a reviewed candidate into an authoritative Requirement."""

    def __init__(
        self,
        candidates: RequirementCandidateRepository,
        scopes: RequirementScopeCandidateRepository,
        requirements: RequirementRepository,
        products: ProductRepository,
        hs_codes: HSCodeRepository,
        countries: CountryRepository,
        markets: MarketRepository,
        evidence: EvidenceRepository,
        reviews: RequirementCandidateReviewRepository,
    ) -> None:
        self.candidates = candidates
        self.scopes = scopes
        self.requirements = requirements
        self.products = products
        self.hs_codes = hs_codes
        self.countries = countries
        self.markets = markets
        self.evidence = evidence
        self.reviews = reviews

    def publish(self, decision: RequirementPublicationDecision) -> Requirement:
        candidate = self.candidates.get(decision.candidate_id)
        if candidate is None:
            raise ValueError("Requirement candidate does not exist")
        if candidate.status is not RequirementCandidateStatus.REVIEWED:
            raise ValueError("Only a REVIEWED requirement candidate can be published")

        scope = self.scopes.get(decision.candidate_id)
        if scope is None:
            raise ValueError("Requirement scope must be reviewed before publication")
        if not decision.scope_reviewed:
            raise ValueError("Requirement scope review is required")
        if not decision.reviewer_reference.strip():
            raise ValueError("Reviewer reference is required")
        if not decision.evidence_ids or any(
            not evidence_id.strip() for evidence_id in decision.evidence_ids
        ):
            raise ValueError("At least one valid evidence reference is required")
        if len(set(decision.evidence_ids)) != len(decision.evidence_ids):
            raise ValueError("Evidence references must be unique")
        if decision.effective_to and decision.effective_to <= decision.effective_from:
            raise ValueError("Requirement effective_to must be after effective_from")

        latest_review = self.reviews.get_latest_for_candidate(candidate.id)
        if (
            latest_review is None
            or latest_review.decision is not RequirementCandidateStatus.REVIEWED
            or not latest_review.scope_reviewed
            or latest_review.scope_is_general != scope.scope_is_general
            or not latest_review.conditions_reviewed
        ):
            raise ValueError(
                "The latest candidate review must confirm the current scope classification "
                "and condition review"
            )

        specific_dimensions = any(
            (
                scope.product_ids,
                scope.hs_codes,
                scope.origin_country_codes,
                scope.destination_market_codes,
            )
        )
        if scope.scope_is_general and specific_dimensions:
            raise ValueError(
                "General scope cannot include specific applicability dimensions"
            )
        if not scope.scope_is_general and not specific_dimensions:
            raise ValueError(
                "Incomplete scope cannot be published as an authoritative requirement"
            )
        if decision.general_scope_confirmed != scope.scope_is_general:
            raise ValueError(
                "Publication general-scope confirmation must match the reviewed scope"
            )
        if scope.conditions:
            raise ValueError(
                "Unstructured scope conditions must be resolved before publication"
            )

        products = []
        for product_id in scope.product_ids:
            value = self.products.get(product_id)
            if value is None:
                raise ValueError(f"Unknown product: {product_id}")
            products.append(value)

        hs_values = []
        for version_id, code in scope.hs_codes:
            hs_value = self.hs_codes.get(version_id, code)
            if hs_value is None:
                raise ValueError(f"Unknown HS code: {version_id}/{code}")
            hs_values.append(hs_value)

        countries = []
        for code in scope.origin_country_codes:
            country_value = self.countries.get(code)
            if country_value is None:
                raise ValueError(f"Unknown origin country: {code}")
            countries.append(country_value)

        markets = []
        for code in scope.destination_market_codes:
            market_value = self.markets.get(code)
            if market_value is None:
                raise ValueError(f"Unknown destination market: {code}")
            markets.append(market_value)

        for evidence_id in decision.evidence_ids:
            item = self.evidence.get(evidence_id)
            if item is None or not item.verified:
                raise ValueError(
                    f"Evidence must exist and be verified before publication: {evidence_id}"
                )
            if (
                item.document_id != candidate.document_id
                and item.provision_id != candidate.provision_id
            ):
                raise ValueError(
                    f"Evidence is not linked to the candidate's source provision: {evidence_id}"
                )

        requirement = Requirement(
            id=str(uuid4()),
            name=candidate.proposed_name,
            effective_from=decision.effective_from,
            effective_to=decision.effective_to,
            products=frozenset(products),
            hs_codes=frozenset(hs_values),
            origin_countries=frozenset(countries),
            destination_markets=frozenset(markets),
            evidence_ids=tuple(decision.evidence_ids),
            scope_is_general=scope.scope_is_general,
        )
        self.requirements.add(requirement)
        self.candidates.set_status(candidate.id, RequirementCandidateStatus.ACCEPTED)
        return requirement
