"""Deterministically segment immutable extraction text into review candidates."""

import hashlib
import re

from packages.domain.source.extraction import ExtractionSegment
from packages.domain.source.provision_candidates import ProvisionCandidate

# Boundaries are deliberately structural: blank-line paragraphs and list markers
# at the beginning of a physical line. Sentence punctuation is never a boundary.
_LIST_ITEM_START = re.compile(
    r"^[ \t]*(?:\(\d+\)|\([ivxlcdm]+\)|\d+[.)]|[ivxlcdm]+[.)]|[a-z][.)])[ \t]+",
    re.IGNORECASE | re.MULTILINE,
)
_PARAGRAPH_BREAK = re.compile(r"\n[ \t]*\n+")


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
                text = segment.text[start:end]
                if not text.strip():
                    continue
                locator = self._candidate_locator(segment, start, end)
                digest = hashlib.sha256(
                    f"{segment.id}:{start}:{end}".encode()
                ).hexdigest()[:32]
                candidates.append(
                    ProvisionCandidate(
                        id=f"cand:{digest}",
                        document_id=document_id,
                        artifact_id=segment.artifact_id,
                        extraction_segment_id=segment.id,
                        text=text,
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
        boundaries.update(match.start() for match in _LIST_ITEM_START.finditer(text))

        ordered = sorted(boundaries)
        spans: list[tuple[int, int]] = []
        for start, end in zip(ordered, ordered[1:], strict=False):
            while start < end and text[start].isspace():
                start += 1
            while end > start and text[end - 1].isspace():
                end -= 1
            if start < end:
                spans.append((start, end))
        return spans

    @staticmethod
    def _candidate_locator(
        segment: ExtractionSegment,
        start: int,
        end: int,
    ) -> str:
        parent = segment.locator or ProvisionCandidateExtractor._fallback_locator(
            segment
        )
        return f"{parent};segment_chars={start}-{end}"

    @staticmethod
    def _fallback_locator(segment: ExtractionSegment) -> str:
        if segment.page_number is not None:
            return f"page={segment.page_number};sequence={segment.sequence}"
        return f"sequence={segment.sequence}"
