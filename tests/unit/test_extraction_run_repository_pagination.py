import pytest

from infrastructure.database import repositories


class ScalarResultStub:
    def all(self):
        return []


class SessionStub:
    def __init__(self):
        self.statement = None

    def scalars(self, statement):
        self.statement = statement
        return ScalarResultStub()


@pytest.mark.parametrize(
    ("repository_name", "method_name", "identifier"),
    [
        ("SqlAlchemyDocumentRelationshipRepository", "list_for_version", "version-1"),
        ("SqlAlchemyDocumentVersionRepository", "list_for_document", "document-1"),
        ("SqlAlchemyAcquisitionEventRepository", "list_for_source", "source-1"),
        ("SqlAlchemySourceArtifactRepository", "list_for_document_version", "version-1"),
        ("SqlAlchemyExtractionRunRepository", "list_for_artifact", "artifact-1"),
        ("SqlAlchemyExtractionComparisonRepository", "list_for_extraction", "extraction-1"),
        ("SqlAlchemyExtractionSegmentRepository", "list_for_artifact", "artifact-1"),
        ("SqlAlchemyExtractionSegmentRepository", "list_for_extraction", "extraction-1"),
        ("SqlAlchemyExtractionDiffRepository", "list_for_comparison", "comparison-1"),
        ("SqlAlchemyExtractionDiffEntryRepository", "list_for_diff", "diff-1"),
    ],
)
@pytest.mark.parametrize("limit", [1, None])
def test_scalar_repository_pagination_is_applied_before_execution(
    repository_name,
    method_name,
    identifier,
    limit,
):
    session = SessionStub()
    repository_type = getattr(repositories, repository_name)
    repository = repository_type(session)

    result = getattr(repository, method_name)(identifier, limit=limit)

    assert result == []
    assert session.statement is not None
    if limit is None:
        assert session.statement._limit_clause is None
    else:
        assert session.statement._limit_clause is not None
