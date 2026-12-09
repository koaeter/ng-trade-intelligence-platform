import pytest

from packages.application.requirement.candidate_extraction import (
    RequirementCandidateExtractor,
)
from packages.application.requirement.create_candidate_from_provision import (
    CreateRequirementCandidateFromProvision,
)
from packages.domain.requirement.candidates import (
    RequirementCandidate,
    RequirementCandidateStatus,
)
from packages.domain.source.models import Provision


class Provisions:
    def __init__(self, provision=None):
        self.provision = provision

    def get(self, provision_id):
        if self.provision is None or self.provision.id != provision_id:
            return None
        return self.provision


class Candidates:
    def __init__(self, existing=None):
        self.items = list(existing or [])
        self.added = []

    def list_for_provision(self, provision_id):
        return [item for item in self.items if item.provision_id == provision_id]

    def add(self, candidate):
        self.added.append(candidate)
        self.items.append(candidate)


def make_provision(text="An exporter must obtain a certificate of origin."):
    return Provision(
        "provision-1",
        "document-1",
        "section=4",
        text,
        "DOCUMENT_REQUIREMENT",
        "provision-candidate-1",
    )


def make_service(provision, candidates):
    return CreateRequirementCandidateFromProvision(
        Provisions(provision),
        candidates,
        RequirementCandidateExtractor(),
    )


def test_create_requirement_candidate_from_accepted_provision():
    candidates = Candidates()
    result = make_service(make_provision(), candidates).execute("provision-1")

    assert result.provision_id == "provision-1"
    assert result.document_id == "document-1"
    assert result.status == RequirementCandidateStatus.EXTRACTED
    assert result.text == "An exporter must obtain a certificate of origin."
    assert candidates.added == [result]


def test_requirement_candidate_creation_is_idempotent_and_preserves_review_state():
    provision = make_provision()
    generated = RequirementCandidateExtractor().extract([provision])[0]
    reviewed = RequirementCandidate(
        generated.id,
        generated.provision_id,
        generated.document_id,
        generated.proposed_name,
        generated.text,
        RequirementCandidateStatus.REVIEWED,
    )
    candidates = Candidates([reviewed])

    result = make_service(provision, candidates).execute("provision-1")

    assert result == reviewed
    assert candidates.added == []


def test_conflicting_existing_requirement_candidate_is_rejected():
    provision = make_provision()
    existing = RequirementCandidate(
        "provision-1:requirement-candidate",
        "provision-1",
        "different-document",
        "Conflicting title",
        "Conflicting text",
    )
    candidates = Candidates([existing])

    with pytest.raises(ValueError, match="conflicts"):
        make_service(provision, candidates).execute("provision-1")

    assert candidates.added == []


def test_missing_provision_is_rejected():
    with pytest.raises(ValueError, match="does not exist"):
        make_service(None, Candidates()).execute("missing")


def test_blank_provision_text_is_rejected():
    with pytest.raises(ValueError, match="usable requirement text"):
        make_service(make_provision("   "), Candidates()).execute("provision-1")
