import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "./App";

const documentRecord = {
  id: "doc-nafdac-food-export-permit-guideline",
  source_id: "nafdac-food-export-permit-guideline",
  title: "NAFDAC Guidelines for Export of Food Commodities",
  document_type: "GUIDELINE",
  publication_date: null,
  effective_from: null,
  effective_to: null,
  version_label: "UNSPECIFIED",
};

const candidate = {
  id: "candidate-001",
  document_id: documentRecord.id,
  artifact_id: "artifact-001",
  extraction_segment_id: "segment-001",
  text: "An exporter must obtain an export certificate.",
  locator: "page=2",
  source_start: null,
  source_end: null,
  candidate_type: "UNCLASSIFIED",
  status: "UNCLASSIFIED",
};

const reviewPackage = {
  candidate,
  source: {
    id: "source-001",
    name: "NAFDAC export guideline",
    organization: "NAFDAC",
    source_type: "OFFICIAL_GUIDELINE",
    jurisdiction: "ng",
    official_url: "https://nafdac.gov.ng/guideline.pdf",
    status: "CANDIDATE",
  },
  document: {
    id: documentRecord.id,
    title: documentRecord.title,
    document_type: "GUIDELINE",
    publication_date: null,
    effective_from: null,
    effective_to: null,
    version_label: "UNSPECIFIED",
  },
  artifact: {
    id: "artifact-001",
    kind: "PDF",
    checksum_sha256: "a".repeat(64),
    acquired_at: "2026-12-01T10:00:00Z",
    mime_type: "application/pdf",
    original_filename: "nafdac-guideline.pdf",
    processing_state: "EXTRACTED",
    acquisition_event_id: "acquisition-001",
  },
  extraction: {
    id: "extraction-001",
    artifact_id: "artifact-001",
    input_checksum_sha256: "a".repeat(64),
    extractor: "pypdf-extractor",
    extractor_version: "1",
    extracted_at: "2026-12-01T10:05:00Z",
    ocr_used: false,
  },
  segment: {
    id: "segment-001",
    artifact_id: "artifact-001",
    extraction_id: "extraction-001",
    sequence: 0,
    text: candidate.text,
    page_number: 2,
    section: null,
    source_start: 0,
    source_end: 47,
    locator: "page=2",
  },
  context_segments: [
    {
      id: "segment-000",
      artifact_id: "artifact-001",
      extraction_id: "extraction-001",
      sequence: 0,
      text: "The list begins on the previous page.",
      page_number: 1,
      section: null,
      source_start: 0,
      source_end: 37,
      locator: "page=1",
      relationship: "PREVIOUS",
    },
    {
      id: "segment-001",
      artifact_id: "artifact-001",
      extraction_id: "extraction-001",
      sequence: 1,
      text: candidate.text,
      page_number: 2,
      section: null,
      source_start: 0,
      source_end: 47,
      locator: "page=2",
      relationship: "CURRENT",
    },
    {
      id: "segment-002",
      artifact_id: "artifact-001",
      extraction_id: "extraction-001",
      sequence: 2,
      text: "The list continues on the next page.",
      page_number: 3,
      section: null,
      source_start: 0,
      source_end: 36,
      locator: "page=3",
      relationship: "NEXT",
    },
  ],
  reviews: [],
};

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("provision-candidate review workspace", () => {
  it("loads a registered document, candidates and provenance package using read-only requests", async () => {
    const requests: Array<{ url: string; method: string }> = [];
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      const method = init?.method ?? "GET";
      requests.push({ url, method });

      if (url === "/health") return jsonResponse({ status: "ok" });
      if (url.startsWith("/api/v1/documents?")) return jsonResponse([documentRecord]);
      if (url.startsWith("/api/v1/provision-candidates?")) return jsonResponse([candidate]);
      if (url.endsWith("/review-package")) return jsonResponse(reviewPackage);
      return jsonResponse({ detail: "Unexpected test request" }, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<App />);

    const documentPicker = await screen.findByRole("combobox", {
      name: "Choose a registered document",
    });
    expect(documentPicker).toHaveValue(documentRecord.id);

    fireEvent.click(screen.getByRole("button", { name: /find candidates/i }));

    expect(await screen.findByText("NAFDAC export guideline")).toBeInTheDocument();
    expect((await screen.findAllByText(candidate.text)).length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText("pypdf-extractor")).toBeInTheDocument();
    expect(screen.getByText("ACQUIRED ARTIFACT SHA-256")).toBeInTheDocument();
    expect(screen.getByText("Adjacent extraction context")).toBeInTheDocument();
    expect(screen.getByText("The list begins on the previous page.")).toBeInTheDocument();
    expect(screen.getByText("The list continues on the next page.")).toBeInTheDocument();
    expect(screen.getByText("Reading aid only · not part of the selected candidate")).toBeInTheDocument();
    expect(screen.getByText("No review decisions have been recorded for this candidate.")).toBeInTheDocument();

    await waitFor(() => {
      expect(requests.some((request) => request.url.endsWith("/review-package"))).toBe(true);
    });
    expect(requests.every((request) => request.method === "GET")).toBe(true);
    expect(requests.some((request) => request.method === "POST" || request.method === "PATCH")).toBe(false);
  });

  it("shows a clear error when the requested document is not available", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url === "/health") return jsonResponse({ status: "ok" });
      if (url.startsWith("/api/v1/documents?")) return jsonResponse([]);
      if (url.startsWith("/api/v1/provision-candidates?")) {
        return jsonResponse({ detail: "Document not found" }, 404);
      }
      return jsonResponse({ detail: "Not found" }, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: /find candidates/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Document not found");
  });
});
