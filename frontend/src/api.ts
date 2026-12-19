import type {
  ChunkCompareResponse,
  DocumentSummary,
  ParseResponse,
  QAResponse,
} from "./types";

async function apiFetch<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`API error (${res.status}): ${detail}`);
  }
  return (await res.json()) as T;
}

export function fetchDocuments(): Promise<DocumentSummary[]> {
  return apiFetch<DocumentSummary[]>("/api/documents");
}

export function parseDocument(params: {
  doc_id: string;
  ocr_confidence_threshold: number;
  redact_pii: boolean;
  show_table_cells: boolean;
}): Promise<ParseResponse> {
  return apiFetch<ParseResponse>("/api/document/parse", {
    method: "POST",
    body: JSON.stringify(params),
  });
}

export function runDocumentQA(params: {
  doc_id: string;
  question: string;
  redact_pii: boolean;
  top_k?: number;
}): Promise<QAResponse> {
  return apiFetch<QAResponse>("/api/document/qa", {
    method: "POST",
    body: JSON.stringify({ top_k: 3, ...params }),
  });
}

export function compareChunking(params: {
  doc_id: string;
  naive_window_chars: number;
  naive_overlap_chars: number;
}): Promise<ChunkCompareResponse> {
  return apiFetch<ChunkCompareResponse>("/api/chunking/compare", {
    method: "POST",
    body: JSON.stringify(params),
  });
}
