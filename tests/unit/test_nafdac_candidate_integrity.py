from types import SimpleNamespace

import pytest

from scripts.validate_nafdac_real_source import _assert_candidate_integrity


def _segment(text: str, segment_id: str = "segment-1"):
    return SimpleNamespace(id=segment_id, text=text)


def _candidate(
    text: str,
    start: int,
    end: int,
    candidate_id: str = "candidate-1",
    segment_id: str = "segment-1",
):
    return SimpleNamespace(
        id=candidate_id,
        extraction_segment_id=segment_id,
        source_start=start,
        source_end=end,
        text=text,
    )


def test_candidate_integrity_accepts_exact_non_overlapping_source_partition():
    segment = _segment("Intro:\n\n(a) First.\n(b) Second.")
    candidates = [
        _candidate("Intro:", 0, 6),
        _candidate("(a) First.", 8, 18, "candidate-2"),
        _candidate("(b) Second.", 19, 30, "candidate-3"),
    ]

    _assert_candidate_integrity([segment], candidates)


def test_candidate_integrity_rejects_source_text_gaps():
    segment = _segment("First. Missing. Last.")
    candidates = [
        _candidate("First.", 0, 6),
        _candidate("Last.", 16, 21, "candidate-2"),
    ]

    with pytest.raises(RuntimeError, match="uncovered"):
        _assert_candidate_integrity([segment], candidates)


def test_candidate_integrity_rejects_overlapping_spans():
    segment = _segment("First. Second.")
    candidates = [
        _candidate("First. Seco", 0, 11),
        _candidate("Second.", 7, 14, "candidate-2"),
    ]

    with pytest.raises(RuntimeError, match="overlap"):
        _assert_candidate_integrity([segment], candidates)


def test_candidate_integrity_rejects_text_that_differs_from_source_span():
    segment = _segment("First.")
    candidate = _candidate("Wrong.", 0, 6)

    with pytest.raises(RuntimeError, match="does not match"):
        _assert_candidate_integrity([segment], [candidate])


def test_candidate_integrity_rejects_duplicate_ids():
    segment = _segment("One. Two.")
    candidates = [
        _candidate("One.", 0, 4),
        _candidate("Two.", 5, 9, "candidate-1"),
    ]

    with pytest.raises(RuntimeError, match="not unique"):
        _assert_candidate_integrity([segment], candidates)


def test_candidate_integrity_rejects_nonempty_segment_without_candidates():
    with pytest.raises(RuntimeError, match="no candidates"):
        _assert_candidate_integrity([_segment("Source text")], [])


def test_candidate_integrity_accepts_whitespace_only_segment_without_candidates():
    _assert_candidate_integrity([_segment(" \n\t")], [])
