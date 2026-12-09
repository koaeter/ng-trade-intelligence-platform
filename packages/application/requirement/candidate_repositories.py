from typing import Protocol

from packages.domain.requirement.candidates import (
    RequirementCandidate,
    RequirementCandidateStatus,
)


class RequirementCandidateRepository(Protocol):
    def add(self, candidate: RequirementCandidate) -> None: ...

    def get(self, candidate_id: str) -> RequirementCandidate | None: ...

    def list_for_provision(
        self, provision_id: str, limit: int | None = None, offset: int = 0
    ) -> list[RequirementCandidate]: ...

    def set_status(self, candidate_id: str, status: RequirementCandidateStatus) -> None: ...
