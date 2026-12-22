import pytest

from packages.application.source.provision_extraction import ProvisionCandidateExtractor
from packages.domain.source.extraction import ExtractionSegment


def _extract(text: str) -> list[str]:
    segment = ExtractionSegment(
        "run:segment:0",
        "artifact-1",
        0,
        text,
        page_number=1,
        locator="page=1",
        extraction_id="run",
    )
    candidates = ProvisionCandidateExtractor().extract("document-1", [segment])
    for candidate in candidates:
        assert text[candidate.source_start : candidate.source_end] == candidate.text
    return [candidate.text for candidate in candidates]


def test_lettered_list_items_each_become_a_candidate():
    text = (
        "Documents required:\n"
        "(a) the invoice;\n"
        "(b) the permit;\n"
        "(c) the certificate;\n"
        "(d) the receipt;\n"
        "(e) the form."
    )

    assert _extract(text) == [
        "Documents required:",
        "(a) the invoice;",
        "(b) the permit;",
        "(c) the certificate;",
        "(d) the receipt;",
        "(e) the form.",
    ]


@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "(i) one\n(ii) two\n(iii) three\n(iv) four",
            ["(i) one", "(ii) two", "(iii) three", "(iv) four"],
        ),
        ("1. one\n2) two\n(3) three", ["1. one", "2) two", "(3) three"]),
        ("a. one\nb) two\n(C) three", ["a. one", "b) two", "(C) three"]),
        ("A) one\nB) two\nIV. four", ["A) one", "B) two", "IV. four"]),
    ],
)
def test_common_list_marker_styles_are_boundaries(text, expected):
    assert _extract(text) == expected


def test_marker_alone_on_its_line_stays_with_the_text_that_follows():
    text = "(1)\nThe exporter shall apply.\n(2)\nThe agency shall respond."

    assert _extract(text) == [
        "(1)\nThe exporter shall apply.",
        "(2)\nThe agency shall respond.",
    ]


def test_marker_alone_on_its_line_handles_crlf_and_trailing_space():
    text = "(1) \r\nText one\r\n(2)\r\nText two"

    assert _extract(text) == ["(1) \r\nText one", "(2)\r\nText two"]


def test_consecutive_bare_markers_do_not_leave_a_marker_only_candidate():
    text = "(1)\n(a) First item.\n(b) Second item."

    assert _extract(text) == ["(1)\n(a) First item.", "(b) Second item."]


def test_marker_with_nothing_after_it_is_retained_as_found():
    assert _extract("1.") == ["1."]
    assert _extract("Some text\n(1)") == ["Some text\n(1)"]


def test_wrapped_line_starting_with_a_year_is_not_a_list_item():
    text = "The licence remains valid until\n2027. Renewal applications open in June."

    assert _extract(text) == [text]


def test_numeric_markers_with_up_to_three_digits_still_split():
    text = "1. one\n12. twelve\n100. hundred"

    assert _extract(text) == ["1. one", "12. twelve", "100. hundred"]


def test_wrapped_line_starting_with_an_uppercase_initial_is_not_a_list_item():
    text = "The certificate was signed by\nA. Okafor, on behalf of the Agency."

    assert _extract(text) == [text]


def test_roman_looking_words_are_not_list_markers():
    text = "Notes on\nMill. Fees apply to each\nDid. Not a marker either."

    assert _extract(text) == [text]


def test_marker_candidates_keep_deterministic_ids_and_offsets():
    segment = ExtractionSegment(
        "run:segment:0",
        "artifact-1",
        0,
        "(1)\nFirst.\n(a) Second.",
        extraction_id="run",
    )
    extractor = ProvisionCandidateExtractor()

    first = extractor.extract("document-1", [segment])
    second = extractor.extract("document-1", [segment])

    assert first == second
    assert [(c.source_start, c.source_end) for c in first] == [(0, 10), (11, 22)]
    assert len({c.id for c in first}) == len(first)
