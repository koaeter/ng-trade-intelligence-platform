import { useCallback, useEffect, useState } from "react";

type DocumentRecord = {
  id: string;
  source_id: string;
  title: string;
  document_type: string;
  publication_date: string | null;
  effective_from: string | null;
  effective_to: string | null;
  version_label: string | null;
};

type Candidate = {
  id: string;
  document_id: string;
  artifact_id: string;
  extraction_segment_id: string;
  text: string;
  locator: string;
  source_start: number | null;
  source_end: number | null;
  candidate_type: string;
  status: string;
};

type Review = {
  id: string;
  candidate_id: string;
  reviewer_reference: string;
  decision: string;
  reason: string | null;
  reviewed_at: string;
};

type ReviewPackage = {
  candidate: Candidate;
  source: {
    id: string;
    name: string;
    organization: string;
    source_type: string;
    jurisdiction: string | null;
    official_url: string | null;
    status: string;
  };
  document: {
    id: string;
    title: string;
    document_type: string;
    publication_date: string | null;
    effective_from: string | null;
    effective_to: string | null;
    version_label: string | null;
  };
  artifact: {
    id: string;
    kind: string;
    checksum_sha256: string;
    acquired_at: string;
    mime_type: string | null;
    original_filename: string | null;
    processing_state: string;
    acquisition_event_id: string | null;
  };
  extraction: {
    id: string;
    artifact_id: string;
    input_checksum_sha256: string;
    extractor: string;
    extractor_version: string;
    extracted_at: string;
    ocr_used: boolean;
  };
  segment: {
    id: string;
    artifact_id: string;
    extraction_id: string | null;
    sequence: number;
    text: string;
    page_number: number | null;
    section: string | null;
    source_start: number | null;
    source_end: number | null;
    locator: string | null;
  };
  context_segments: Array<{
    id: string;
    artifact_id: string;
    extraction_id: string | null;
    sequence: number;
    text: string;
    page_number: number | null;
    section: string | null;
    source_start: number | null;
    source_end: number | null;
    locator: string | null;
    relationship: "PREVIOUS" | "CURRENT" | "NEXT";
  }>;
  reviews: Review[];
};

const DEFAULT_DOCUMENT_ID = "doc-nafdac-food-export-permit-guideline";

async function api<T>(path: string): Promise<T> {
  const response = await fetch(path, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) message = body.detail;
    } catch {
      // Keep the HTTP status message when the API does not return JSON.
    }
    throw new Error(message);
  }
  return (await response.json()) as T;
}

function dateLabel(value: string | null | undefined): string {
  if (!value) return "Not recorded";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : new Intl.DateTimeFormat("en-GB", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: value.includes("T") ? "2-digit" : undefined,
        minute: value.includes("T") ? "2-digit" : undefined,
      }).format(date);
}

function shortId(value: string): string {
  return value.length > 26 ? `${value.slice(0, 12)}…${value.slice(-8)}` : value;
}

function App() {
  const [documentId, setDocumentId] = useState(DEFAULT_DOCUMENT_ID);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [reviewPackage, setReviewPackage] = useState<ReviewPackage | null>(null);
  const [offset, setOffset] = useState(0);
  const [hasNext, setHasNext] = useState(false);
  const [loadingList, setLoadingList] = useState(false);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [error, setError] = useState("");
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    api<{ status: string }>("/health")
      .then(() => active && setApiOnline(true))
      .catch(() => active && setApiOnline(false));
    api<DocumentRecord[]>("/api/v1/documents?limit=500&offset=0")
      .then((result) => active && setDocuments(result))
      .catch(() => active && setDocuments([]));
    return () => {
      active = false;
    };
  }, []);

  const loadCandidates = useCallback(async (nextOffset = 0) => {
    const cleanId = documentId.trim();
    if (!cleanId) {
      setError("Enter a document ID to find its provision candidates.");
      return;
    }
    setLoadingList(true);
    setError("");
    setReviewPackage(null);
    setSelectedId("");
    try {
      const result = await api<Candidate[]>(
        `/api/v1/provision-candidates?document_id=${encodeURIComponent(cleanId)}&limit=100&offset=${nextOffset}`,
      );
      setCandidates(result);
      setOffset(nextOffset);
      setHasNext(result.length === 100);
      if (result.length > 0) setSelectedId(result[0].id);
    } catch (cause) {
      setCandidates([]);
      setHasNext(false);
      setError(cause instanceof Error ? cause.message : "Unable to load candidates.");
    } finally {
      setLoadingList(false);
    }
  }, [documentId]);

  useEffect(() => {
    if (!selectedId) {
      setReviewPackage(null);
      return;
    }
    let active = true;
    setLoadingDetail(true);
    setError("");
    api<ReviewPackage>(
      `/api/v1/provision-candidates/${encodeURIComponent(selectedId)}/review-package`,
    )
      .then((result) => active && setReviewPackage(result))
      .catch((cause: unknown) => {
        if (active) {
          setReviewPackage(null);
          setError(cause instanceof Error ? cause.message : "Unable to load the review package.");
        }
      })
      .finally(() => active && setLoadingDetail(false));
    return () => {
      active = false;
    };
  }, [selectedId]);

  const openCandidate = (candidateId: string) => {
    setSelectedId(candidateId);
    setReviewPackage(null);
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="NG Trade Intelligence home">
          <span className="brand-mark">NG</span>
          <span className="brand-copy">
            <strong>TRADE INTELLIGENCE</strong>
            <small>REGULATORY KNOWLEDGE PLATFORM</small>
          </span>
        </a>
        <div className="topbar-right">
          <span className={`api-state ${apiOnline ? "online" : apiOnline === false ? "offline" : ""}`}>
            <i />
            {apiOnline === null ? "Checking API" : apiOnline ? "API connected" : "API unavailable"}
          </span>
          <span className="environment-tag">READ ONLY</span>
        </div>
      </header>

      <main className="workspace">
        <section className="page-heading">
          <div>
            <div className="eyebrow">KNOWLEDGE GOVERNANCE / SOURCE REVIEW</div>
            <h1>Provision candidate review</h1>
            <p>Inspect extracted regulatory text alongside its original source and evidence trail.</p>
          </div>
          <div className="heading-note">
            <span className="note-icon">◎</span>
            <span><strong>Evidence first</strong><small>Every candidate stays linked to its provenance.</small></span>
          </div>
        </section>

        <section className="search-panel">
          <div className="search-label">
            <label htmlFor="document-id">DOCUMENT IDENTIFIER</label>
            <span>Search within a registered document</span>
          </div>
          <form
            className="search-form"
            onSubmit={(event) => {
              event.preventDefault();
              void loadCandidates(0);
            }}
          >
            <select
              className="document-select"
              aria-label="Choose a registered document"
              value={documents.some((document) => document.id === documentId) ? documentId : ""}
              onChange={(event) => setDocumentId(event.target.value)}
            >
              <option value="">Choose from registered documents…</option>
              {documents.map((document) => (
                <option key={document.id} value={document.id}>
                  {document.title} — {document.id}
                </option>
              ))}
            </select>
            <input
              id="document-id"
              value={documentId}
              onChange={(event) => setDocumentId(event.target.value)}
              placeholder="Or enter a document ID"
              spellCheck={false}
            />
            <button type="submit" disabled={loadingList}>
              {loadingList ? "Loading…" : "Find candidates"} <span aria-hidden="true">↗</span>
            </button>
          </form>
        </section>

        {error && <div className="error-banner" role="alert"><strong>Unable to complete request</strong><span>{error}</span></div>}

        <div className="content-grid">
          <aside className="candidate-panel">
            <div className="panel-heading">
              <div><span className="eyebrow">EXTRACTION OUTPUT</span><h2>Candidates</h2></div>
              <span className="count-pill">{candidates.length}</span>
            </div>
            {loadingList ? (
              <div className="empty-state"><span className="spinner" />Loading candidates…</div>
            ) : candidates.length === 0 ? (
              <div className="empty-state">
                <span className="empty-icon">⌕</span>
                <strong>No candidates loaded</strong>
                <p>Enter a document ID above to inspect the candidates extracted from that document.</p>
              </div>
            ) : (
              <>
                <div className="candidate-list">
                  {candidates.map((candidate, index) => (
                    <button
                      className={`candidate-item ${selectedId === candidate.id ? "selected" : ""}`}
                      key={candidate.id}
                      onClick={() => openCandidate(candidate.id)}
                      type="button"
                    >
                      <span className="candidate-item-top"><span>CANDIDATE {String(offset + index + 1).padStart(2, "0")}</span><span className="status-dot" /></span>
                      <strong>{candidate.text.slice(0, 116)}{candidate.text.length > 116 ? "…" : ""}</strong>
                      <span className="candidate-item-bottom"><span>{candidate.locator || "Location not recorded"}</span><span>{candidate.status.replaceAll("_", " ")}</span></span>
                    </button>
                  ))}
                </div>
                <div className="pagination">
                  <button type="button" disabled={offset === 0 || loadingList} onClick={() => void loadCandidates(Math.max(0, offset - 100))}>← Previous</button>
                  <span>{offset + 1}–{offset + candidates.length}</span>
                  <button type="button" disabled={!hasNext || loadingList} onClick={() => void loadCandidates(offset + 100)}>Next →</button>
                </div>
              </>
            )}
            <div className="panel-footnote">Candidate text is extracted evidence, not an approved legal provision.</div>
          </aside>

          <section className="detail-panel">
            {loadingDetail ? (
              <div className="detail-loading"><span className="spinner" />Assembling verified provenance…</div>
            ) : reviewPackage ? (
              <>
                <div className="detail-header">
                  <div>
                    <div className="eyebrow">CANDIDATE RECORD / {shortId(reviewPackage.candidate.id)}</div>
                    <h2>Source evidence</h2>
                    <p>{reviewPackage.document.title}</p>
                  </div>
                  <span className="review-status">{reviewPackage.candidate.status.replaceAll("_", " ")}</span>
                </div>

                <div className="source-strip">
                  <div className="source-emblem">S</div>
                  <div className="source-name"><span>REGISTERED AUTHORITY</span><strong>{reviewPackage.source.name}</strong><small>{reviewPackage.source.organization} · {reviewPackage.source.jurisdiction?.toUpperCase() ?? "Jurisdiction not recorded"}</small></div>
                  {reviewPackage.source.official_url && <a className="source-link" href={reviewPackage.source.official_url} target="_blank" rel="noreferrer">Official source ↗</a>}
                </div>

                <section className="evidence-section">
                  <div className="section-title"><span>01</span><h3>Extracted provision candidate</h3></div>
                  <blockquote>{reviewPackage.candidate.text}</blockquote>
                  <div className="evidence-meta">
                    <span><small>PARENT SEGMENT OFFSETS</small><strong>{reviewPackage.candidate.source_start !== null && reviewPackage.candidate.source_end !== null ? `${reviewPackage.candidate.source_start}–${reviewPackage.candidate.source_end}` : "Full segment / legacy record"}</strong></span>
                    <span><small>CLASSIFICATION</small><strong>{reviewPackage.candidate.candidate_type.replaceAll("_", " ")}</strong></span>
                    <span><small>SOURCE LOCATION</small><strong>{reviewPackage.segment.locator || reviewPackage.candidate.locator || "Not recorded"}</strong></span>
                    <span><small>PAGE</small><strong>{reviewPackage.segment.page_number ?? "Not recorded"}</strong></span>
                  </div>
                  <details className="parent-segment-context">
                    <summary>View complete parent extraction segment</summary>
                    <pre>{reviewPackage.segment.text}</pre>
                  </details>
                  <div className="adjacent-context" aria-label="Adjacent extraction context">
                    <div className="adjacent-context-heading">
                      <strong>Adjacent extraction context</strong>
                      <span>Reading aid only · not part of the selected candidate</span>
                    </div>
                    {reviewPackage.context_segments.filter((item) => item.relationship !== "CURRENT").length === 0 ? (
                      <p className="muted-copy">No adjacent extraction segments are available in this extraction run.</p>
                    ) : (
                      reviewPackage.context_segments.filter((item) => item.relationship !== "CURRENT").map((item) => (
                        <article className="adjacent-context-item" key={item.id}>
                          <div>
                            <span>{item.relationship === "PREVIOUS" ? "Previous segment" : "Next segment"}</span>
                            <small>{item.page_number !== null ? `Page ${item.page_number}` : `Sequence ${item.sequence}`}</small>
                          </div>
                          <pre>{item.text}</pre>
                        </article>
                      ))
                    )}
                  </div>
                </section>

                <section className="evidence-section">
                  <div className="section-title"><span>02</span><h3>Document and acquisition</h3></div>
                  <div className="metadata-grid">
                    <Meta label="Document type" value={reviewPackage.document.document_type} />
                    <Meta label="Version label" value={reviewPackage.document.version_label} />
                    <Meta label="Publication date" value={reviewPackage.document.publication_date} date />
                    <Meta label="Effective period" value={reviewPackage.document.effective_from ? `${reviewPackage.document.effective_from} — ${reviewPackage.document.effective_to ?? "Open"}` : null} />
                    <Meta label="Acquired" value={reviewPackage.artifact.acquired_at} date />
                    <Meta label="Artifact format" value={reviewPackage.artifact.mime_type ?? reviewPackage.artifact.kind} />
                    <Meta label="Processing state" value={reviewPackage.artifact.processing_state} />
                    <Meta label="Original filename" value={reviewPackage.artifact.original_filename} />
                  </div>
                  <div className="hash-block"><small>ACQUIRED ARTIFACT SHA-256</small><code>{reviewPackage.artifact.checksum_sha256}</code></div>
                </section>

                <section className="evidence-section">
                  <div className="section-title"><span>03</span><h3>Extraction provenance</h3></div>
                  <div className="metadata-grid">
                    <Meta label="Extraction engine" value={reviewPackage.extraction.extractor} />
                    <Meta label="Engine version" value={reviewPackage.extraction.extractor_version} />
                    <Meta label="Extracted" value={reviewPackage.extraction.extracted_at} date />
                    <Meta label="OCR used" value={reviewPackage.extraction.ocr_used ? "Yes" : "No"} />
                    <Meta label="Segment sequence" value={String(reviewPackage.segment.sequence)} />
                    <Meta label="Text offsets" value={reviewPackage.segment.source_start !== null && reviewPackage.segment.source_end !== null ? `${reviewPackage.segment.source_start}–${reviewPackage.segment.source_end}` : null} />
                  </div>
                  <div className="id-list">
                    <IdRow label="Artifact ID" value={reviewPackage.artifact.id} />
                    <IdRow label="Extraction run" value={reviewPackage.extraction.id} />
                    <IdRow label="Segment ID" value={reviewPackage.segment.id} />
                    <IdRow label="Acquisition event" value={reviewPackage.artifact.acquisition_event_id} />
                  </div>
                </section>

                <section className="evidence-section review-history">
                  <div className="section-title"><span>04</span><h3>Recorded review history</h3><span className="history-count">{reviewPackage.reviews.length} records</span></div>
                  {reviewPackage.reviews.length === 0 ? (
                    <p className="muted-copy">No review decisions have been recorded for this candidate.</p>
                  ) : (
                    <div className="history-list">
                      {reviewPackage.reviews.map((review) => (
                        <article className="history-item" key={review.id}>
                          <div><strong>{review.decision.replaceAll("_", " ")}</strong><small>{review.reviewer_reference} · {dateLabel(review.reviewed_at)}</small></div>
                          <p>{review.reason || "No reason recorded."}</p>
                        </article>
                      ))}
                    </div>
                  )}
                </section>
              </>
            ) : (
              <div className="detail-placeholder">
                <div className="placeholder-art"><span>01</span><span>02</span><span>03</span><span>04</span></div>
                <h2>Review with context</h2>
                <p>Select a candidate to inspect its extracted text, registered authority, source document, artifact checksum, extraction details and recorded review history.</p>
                <div className="placeholder-rule"><span /> Provenance is validated before it is displayed.</div>
              </div>
            )}
          </section>
        </div>
        <footer className="workspace-footer">
          <span>NG TRADE INTELLIGENCE PLATFORM</span>
          <span>Evidence-linked knowledge · Human-governed decisions</span>
        </footer>
      </main>
      <div className="governance-banner"><strong>Governance boundary</strong><span>This workspace is read-only. It does not approve candidates, create provisions or determine legal applicability. Mutation operations remain disabled pending verified authentication and authorization.</span></div>
    </div>
  );
}

function Meta({ label, value, date = false }: { label: string; value: string | null | undefined; date?: boolean }) {
  return <div className="meta-item"><small>{label}</small><strong>{value ? (date ? dateLabel(value) : value.replaceAll("_", " ")) : "Not recorded"}</strong></div>;
}

function IdRow({ label, value }: { label: string; value: string | null }) {
  if (!value) return null;
  return <div className="id-row"><span>{label}</span><code title={value}>{shortId(value)}</code><button type="button" onClick={() => void navigator.clipboard?.writeText(value)} aria-label={`Copy ${label}`}>Copy</button></div>;
}

export default App;