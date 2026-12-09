from datetime import date

from packages.domain.requirement.models import Requirement


def test_requirement_is_effective_on_date_inside_period() -> None:
    requirement = Requirement(
        id="req-1",
        name="Sample export requirement",
        effective_from=date(2026, 1, 1),
    )

    assert requirement.is_effective_on(date(2026, 9, 21))


def test_requirement_is_not_effective_before_start() -> None:
    requirement = Requirement(
        id="req-1",
        name="Sample export requirement",
        effective_from=date(2026, 1, 1),
    )

    assert not requirement.is_effective_on(date(2025, 12, 31))


def test_requirement_end_date_is_exclusive() -> None:
    requirement = Requirement(
        id="req-1",
        name="Sample export requirement",
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
    )

    assert requirement.is_effective_on(date(2026, 12, 31))
    assert not requirement.is_effective_on(date(2027, 1, 1))


def test_explicit_general_requirement_matches_all_export_scopes():
    requirement = Requirement(
        id="req-general",
        name="General exporter obligation",
        effective_from=date(2026, 1, 1),
        scope_is_general=True,
    )

    from packages.domain.catalog.models import Country, HSCode, Market, Product

    assert requirement.scope_matches(
        Product("p1", "Cocoa"),
        HSCode("HS2022", "1801", "Cocoa beans"),
        Country("NG", "Nigeria"),
        Market("EU", "European Union", None),
    ) is True


def test_unclassified_empty_requirement_scope_is_unresolved():
    requirement = Requirement(
        id="req-unclassified",
        name="Unclassified scope",
        effective_from=date(2026, 1, 1),
    )

    from packages.domain.catalog.models import Country, HSCode, Market, Product

    assert requirement.scope_matches(
        Product("p1", "Cocoa"),
        HSCode("HS2022", "1801", "Cocoa beans"),
        Country("NG", "Nigeria"),
        Market("EU", "European Union", None),
    ) is None
