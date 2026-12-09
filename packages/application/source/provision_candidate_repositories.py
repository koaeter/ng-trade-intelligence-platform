from typing import Protocol

from packages.domain.source.provision_candidates import ProvisionCandidate, ProvisionCandidateStatus


class ProvisionCandidateRepository(Protocol):
    def add(self, candidate: ProvisionCandidate) -> None: ...

    def get(self, candidate_id: str) -> ProvisionCandidate | None: ...

    def list_for_document(
        self, document_id: str, limit: int | None = None, offset: int = 0
    ) -> list[ProvisionCandidate]: ...

    def set_status(self, candidate_id: str, status: ProvisionCandidateStatus) -> None: ...
