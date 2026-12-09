"""Concrete document extraction adapters and their default registry."""

from infrastructure.extraction.html import HTMLExtractor
from infrastructure.extraction.ooxml import DOCXExtractor, XLSXExtractor
from infrastructure.extraction.pdf import PDFExtractor
from packages.application.source.document_extraction import DocumentExtractor, TextExtractor


def default_document_extractors() -> list[DocumentExtractor]:
    """Return supported adapters in deterministic, non-overlapping order."""
    return [PDFExtractor(), HTMLExtractor(), DOCXExtractor(), XLSXExtractor(), TextExtractor()]
