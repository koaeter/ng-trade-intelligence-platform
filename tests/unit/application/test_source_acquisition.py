import pytest

from infrastructure.acquisition.http import HTTPSourceFetcher
from packages.application.source.source_acquisition import SourceAcquisitionPolicy


def test_source_policy_requires_allowlisted_https_host():
    fetcher = HTTPSourceFetcher(SourceAcquisitionPolicy(frozenset({"example.gov"})))

    with pytest.raises(ValueError, match="requires HTTPS"):
        fetcher.fetch("http://example.gov/document.pdf")


def test_source_policy_rejects_unknown_host():
    fetcher = HTTPSourceFetcher(SourceAcquisitionPolicy(frozenset({"example.gov"})))

    with pytest.raises(ValueError, match="not allowlisted"):
        fetcher.fetch("https://untrusted.example/document.pdf")


def test_source_policy_rejects_url_credentials():
    fetcher = HTTPSourceFetcher(SourceAcquisitionPolicy(frozenset({"example.gov"})))

    with pytest.raises(ValueError, match="must not contain credentials"):
        fetcher.fetch("https://user:password@example.gov/document.pdf")


def test_source_policy_rejects_nonstandard_https_port():
    fetcher = HTTPSourceFetcher(SourceAcquisitionPolicy(frozenset({"example.gov"})))

    with pytest.raises(ValueError, match="default HTTPS port 443"):
        fetcher.fetch("https://example.gov:8443/document.pdf")


def test_source_policy_rejects_non_public_ip_even_if_allowlisted():
    fetcher = HTTPSourceFetcher(SourceAcquisitionPolicy(frozenset({"127.0.0.1"})))

    with pytest.raises(ValueError, match="Non-public source IP"):
        fetcher.fetch("https://127.0.0.1/document.pdf")
