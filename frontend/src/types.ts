export type RegionType = "HEADER" | "KEY_VALUE" | "TABLE" | "CLAUSE" | "SIGNATURE" | "WARNING";
export type AuditSeverity = "PASS" | "WARN" | "FAIL";

export interface TableCellBox {
  cell_id: string;
  row_index: number;
  col_index: number;
  text: string;
  confidence: number;
  bbox: [number, number, number, number];
  is_header: boolean;
  flagged: boolean;
}

export interface LayoutRegion {
  region_id: string;
  region_type: RegionType;
  label: string;
  text: string;
  redacted_text?: string | null;
  confidence: number;
  bbox: [number, number, number, number];
  tokens: number;
  contains_pii: boolean;
  pii_entities: string[];
  key_values: Record<string, string>;
  redacted_key_values?: Record<string, string> | null;
  table_headers: string[];
  table_rows: string[][];
  table_cells: TableCellBox[];
  tags: string[];
}

export interface DocumentSummary {
  doc_id: string;
  title: string;
  short_title: string;
  category: string;
  doc_number: string;
  subtitle: string;
  page_width: number;
  page_height: number;
  region_count: number;
  mean_confidence: number;
  pii_region_count: number;
  warning_count: number;
  sample_questions: string[];
  regions: LayoutRegion[];
}

export interface AuditCheck {
  check_id: string;
  title: string;
  category: string;
  status: AuditSeverity;
  summary: string;
  expected: string;
  observed: string;
  cited_regions: string[];
}

export interface ExtractedTable {
  region_id: string;
  title: string;
  headers: string[];
  rows: string[][];
  flagged_rows: number[];
  csv_export: string;
}

export interface ParseResponse {
  doc_id: string;
  title: string;
  category: string;
  doc_number: string;
  page_width: number;
  page_height: number;
  ocr_confidence_threshold: number;
  redact_pii: boolean;
  show_table_cells: boolean;
  total_regions: number;
  visible_region_count: number;
  filtered_out_count: number;
  mean_confidence: number;
  pii_entities_masked: number;
  regions: LayoutRegion[];
  extracted_json: Record<string, unknown>;
  extracted_tables: ExtractedTable[];
  audit_checks: AuditCheck[];
  audit_summary: { pass: number; warn: number; fail: number };
  compliance_score: number;
}

export interface RetrievedCitation {
  region_id: string;
  region_type: RegionType;
  label: string;
  score: number;
  confidence: number;
  bbox: [number, number, number, number];
  snippet: string;
}

export interface QAResponse {
  doc_id: string;
  question: string;
  answer: string;
  cited_region_ids: string[];
  citations: RetrievedCitation[];
  confidence: number;
  verification_badge: string;
  verification_status: AuditSeverity;
  verification_detail: string;
  retrieval_method: string;
  latency_ms: number;
}

export interface ChunkItem {
  chunk_id: string;
  strategy: "layout_aware" | "naive_fixed";
  source_regions: string[];
  region_types: string[];
  char_count: number;
  token_estimate: number;
  preserves_table: boolean;
  preserves_header: boolean;
  cross_column_corrupted: boolean;
  text: string;
  note: string;
}

export interface ChunkingMetrics {
  chunk_count: number;
  avg_tokens: number;
  table_integrity_pct: number;
  header_preservation_pct: number;
  cross_column_corruption_pct: number;
  qa_recall_at_3: number;
}

export interface ChunkCompareResponse {
  doc_id: string;
  title: string;
  naive_window_chars: number;
  naive_overlap_chars: number;
  layout_metrics: ChunkingMetrics;
  naive_metrics: ChunkingMetrics;
  delta_summary: {
    table_integrity_gain_pts: number;
    header_preservation_gain_pts: number;
    corruption_reduction_pts: number;
    recall_at_3_gain_pts: number;
  };
  layout_chunks: ChunkItem[];
  naive_chunks: ChunkItem[];
}
