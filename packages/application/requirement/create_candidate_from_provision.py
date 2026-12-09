from dataclasses import dataclass

from packages.application.requirement.candidate_extraction import (
    RequirementCandidateExtractor,
)
from packages.application.requirement.candidate_repositories import (
    RequirementCandidateRepository,
)
from packages.application.source.repositories import ProvisionRepository
from packages.domain.requirement.candidates import RequirementCandidate


@dataclass(frozen=True)
class CreateRequirementCandidateFromProvision:
    """Persist one reviewable requirement candidate from an accepted provision."""

    provisions: ProvisionRepository
    candidates: RequirementCandidateRepository
    extractor: RequirementCandidateExtractor

    def execute(self, provision_id: str) -> RequirementCandidate:
        provision = self.provisions.get(provision_id)
        if provision is None:
            raise ValueError("Provision does not exist")

        extracted = self.extractor.extract([provision])
        if len(extracted) != 1:
            raise ValueError("Provision does not contain usable requirement text")
        candidate = extracted[0]

        existing = self.candidates.list_for_provision(provision.id)
        if existing:
            if len(existing) != 1 or not self._matches(existing[0], candidate):
                raise ValueError(
                    "Existing requirement candidate conflicts with its provision"
                )
            return existing[0]

        self.candidates.add(candidate)
        return candidate

    @staticmethod
    def _matches(
        existing: RequirementCandidate,
        candidate: RequirementCandidate,
    ) -> bool:
        return (
            existing.id == candidate.id
            and existing.provision_id == candidate.provision_id
            and existing.document_id == candidate.document_id
            and existing.proposed_name == candidate.proposed_name
            and existing.text == candidate.text
        )
