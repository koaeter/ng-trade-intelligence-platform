from infrastructure.database.repositories import SqlAlchemyExtractionRunRepository


class ScalarResultStub:
    def all(self):
        return []


class SessionStub:
    def __init__(self):
        self.statement = None

    def scalars(self, statement):
        self.statement = statement
        return ScalarResultStub()


def test_extraction_run_limit_is_applied_to_statement_before_execution():
    session = SessionStub()

    result = SqlAlchemyExtractionRunRepository(session).list_for_artifact(
        "artifact-1",
        limit=1,
    )

    assert result == []
    assert session.statement is not None
    assert session.statement._limit_clause is not None


def test_extraction_run_query_omits_limit_when_not_requested():
    session = SessionStub()

    result = SqlAlchemyExtractionRunRepository(session).list_for_artifact(
        "artifact-1",
    )

    assert result == []
    assert session.statement is not None
    assert session.statement._limit_clause is None
