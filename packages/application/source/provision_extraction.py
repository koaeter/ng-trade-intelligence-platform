"""Deterministically segment immutable extraction text into review candidates."""

import hashlib
import re

from packages.domain.source.extraction import ExtractionSegment
from packages.domain.source.provision_candidates import ProvisionCandidate

# Paragraph boundaries are unconditional. Marker boundaries require evidence of
# a consecutive sequence, which avoids splitting wrapped prose on "2027." or
# "A. Okafor" and reduces false positives from isolated marker-like text.
_MARKER = (
    r"(?:"
    r"\((?:\d{1,3}|[A-Za-z]|(?i:[ivxl]{2,6}))\)"
    r"|\d{1,3}[.)]"
    r"|(?i:[ivxl]{2,6})[.)]"
    r"|[a-z][.)]"
    r"|[A-Z]\)"
    r")"
)
_MARKER_LINE = re.compile(
    rf"^[ \t]*(?P<marker>{_MARKER})(?=[ \t]+|[ \t]*\r?\n[ \t]*\S)",
    re.MULTILINE,
)
_BARE_MARKER = re.compile(_MARKER)
_PARAGRAPH_BREAK = re.compile(r"\n[ \t]*\n+")

_ROMAN_VALUES = {
    "i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6,
    "vii": 7, "viii": 8, "ix": 9, "x": 10, "xi": 11,
    "xii": 12, "xiii": 13, "xiv": 14, "xv": 15, "xvi": 16,
    "xvii": 17, "xviii": 18, "xix": 19, "xx": 20,
}


def _marker_identity(marker: str) -> tuple[str, int] | None:
    """Return a marker family and ordinal, without interpreting its content."""
    token = marker.strip("().").lower()
    if token.isdigit():
        return ("numeric", int(token))
    if token in _ROMAN_VALUES and len(token) > 1:
        return ("roman", _ROMAN_VALUES[token])
    if token in {"i", "v", "x"}:
        return ("ambiguous", _ROMAN_VALUES[token])
    if len(token) == 1 and "a" <= token <= "z":
        return ("alpha", ord(token) - ord("a") + 1)
    return None


def _sequence_boundaries(text: str) -> set[int]:
    """Return starts of marker runs containing at least two consecutive items."""
    markers = []
    for match in _MARKER_LINE.finditer(text):
        identity = _marker_identity(match.group("marker"))
        if identity is not None:
            markers.append((match.start(), identity))

    resolved: list[tuple[int, str, int]] = []
    for index, (start, (family, ordinal)) in enumerate(markers):
        if family == "ambiguous":
            previous = markers[index - 1][1] if index else None
            following = markers[index + 1][1] if index + 1 < len(markers) else None
            roman_neighbour = any(
                neighbour is not None
                and neighbour[0] == "roman"
                and abs(neighbour[1] - ordinal) == 1
                for neighbour in (previous, following)
            )
            alpha_ordinal = ord("i") - ord("a") + 1
            alpha_neighbour = any(
                neighbour is not None
                and neighbour[0] == "alpha"
                and abs(neighbour[1] - alpha_ordinal) == 1
                for neighbour in (previous, following)
            )
            if roman_neighbour:
                family = "roman"
            elif alpha_neighbour or ordinal == 1:
                family = "alpha"
                ordinal = alpha_ordinal
            else:
                family = "alpha"
                ordinal = ord("v") - ord("a") + 1 if ordinal == 5 else ord("x") - ord("a") + 1
        elif family == "alpha":
            ordinal = ord(chr(ord("a") + ordinal - 1)) - ord("a") + 1
        resolved.append((start, family, ordinal))

    boundaries: set[int] = set()
    run: list[tuple[int, str, int]] = []
    for item in resolved:
        if run and item[1] == run[-1][1] and item[2] == run[-1][2] + 1:
            run.append(item)
            continue
        if len(run) >= 2:
            boundaries.update(entry[0] for entry in run)
        run = [item]
    if len(run) >= 2:
        boundaries.update(entry[0] for entry in run)
    return boundaries


class ProvisionCandidateExtractor:
    """Create exact-text, page-local review units without legal interpretation.

    Every candidate remains linked to its immutable parent extraction segment.
    If structural boundaries cannot be identified, the non-empty segment is
    retained as one fallback candidate.
    """

    def extract(
        self,
        document_id: str,
        segments: list[ExtractionSegment],
    ) -> list[ProvisionCandidate]:
        candidates: list[ProvisionCandidate] = []
        for segment in sorted(segments, key=lambda item: (item.sequence, item.id)):
            spans = self._spans(segment.text)
            for start, end in spans:
                candidate_text = segment.text[start:end]
                if not candidate_text.strip():
                    continue
                locator = self._candidate_locator(segment, start, end)
                digest = hashlib.sha256(f"{segment.id}:{start}:{end}".encode()).hexdigest()[:32]
                candidates.append(
                    ProvisionCandidate(
                        id=f"cand:{digest}",
                        document_id=document_id,
                        artifact_id=segment.artifact_id,
                        extraction_segment_id=segment.id,
                        text=candidate_text,
                        locator=locator,
                        source_start=start,
                        source_end=end,
                    )
                )
        return candidates

    @classmethod
    def _spans(cls, text: str) -> list[tuple[int, int]]:
        if not text.strip():
            return []

        boundaries = {0, len(text)}
        boundaries.update(match.end() for match in _PARAGRAPH_BREAK.finditer(text))
        boundaries.update(_sequence_boundaries(text))

        ordered = sorted(boundaries)
        spans: list[tuple[int, int]] = []
        pending_marker: tuple[int, int] | None = None
        for start, end in zip(ordered, ordered[1:], strict=False):
            while start < end and text[start].isspace():
                start += 1
            while end > start and text[end - 1].isspace():
                end -= 1
            if start >= end:
                continue
            if pending_marker is not None:
                start, pending_marker = pending_marker[0], None
            if _BARE_MARKER.fullmatch(text, start, end):
                pending_marker = (start, end)
                continue
            spans.append((start, end))
        if pending_marker is not None:
            spans.append(pending_marker)
        return spans

    @staticmethod
    def _candidate_locator(
        segment: ExtractionSegment,
        start: int,
        end: int,
    ) -> str:
        parent = segment.locator or ProvisionCandidateExtractor._fallback_locator(segment)
        return f"{parent};segment_chars={start}-{end}"

    @staticmethod
    def _fallback_locator(segment: ExtractionSegment) -> str:
        if segment.page_number is not None:
            return f"page={segment.page_number};sequence={segment.sequence}"
        return f"sequence={segment.sequence}"
