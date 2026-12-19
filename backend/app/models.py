"""Pydantic data models for DocVision AI — Multimodal Document Intelligence Studio."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

RegionType = Literal["HEADER", "KEY_VALUE", "TABLE", "CLAUSE", "SIGNATURE", "WARNING"]
AuditSeverity = Literal["PASS", "WARN", "FAIL"]


class TableCellBox(BaseModel):
    """Normalized sub-region bounding box for an extracted table cell."""

    cell_id: str
    row_index: int
    col_index: int
    text: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    bbox: List[float] = Field(..., min_length=4, max_length=4)
    is_header: bool = False
    flagged: bool = False


class LayoutRegion(BaseModel):
    """Spatial OCR region with normalized [x1, y1, x2, y2] bounding box (0..1)."""

    region_id: str
    region_type: RegionType
    label: str
    text: str
    redacted_text: Optional[str] = None
    confidence: float = Field(..., ge=0.0, le=1.0)
    bbox: List[float] = Field(..., min_length=4, max_length=4)
    tokens: int
    contains_pii: bool = False
    pii_entities: List[str] = Field(default_factory=list)
    key_values: Dict[str, str] = Field(default_factory=dict)
    redacted_key_values: Optional[Dict[str, str]] = None
    table_headers: List[str] = Field(default_factory=list)
    table_rows: List[List[str]] = Field(default_factory=list)
    table_cells: List[TableCellBox] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)


class DocumentSummary(BaseModel):
    """Summary metadata and sample questions for a document in the studio corpus."""

    doc_id: str
    title: str
    short_title: str
    category: str
    doc_number: str
    subtitle: str
    page_width: int = 600
    page_height: int = 760
    region_count: int
    mean_confidence: float
    pii_region_count: int
    warning_count: int
    sample_questions: List[str]
    regions: List[LayoutRegion]


class AuditCheck(BaseModel):
    """Automated mathematical, clinical, legal, or FinOps verification check."""

    check_id: str
    title: str
    category: str
    status: AuditSeverity
    summary: str
    expected: str
    observed: str
    cited_regions: List[str]


class ExtractedTable(BaseModel):
    """Structured table representation with CSV export."""

    region_id: str
    title: str
    headers: List[str]
    rows: List[List[str]]
    flagged_rows: List[int] = Field(default_factory=list)
    csv_export: str


class ParseRequest(BaseModel):
    """Request payload for POST /api/document/parse."""

    doc_id: str
    ocr_confidence_threshold: float = Field(default=0.80, ge=0.50, le=0.99)
    redact_pii: bool = False
    show_table_cells: bool = True


class ParseResponse(BaseModel):
    """Response payload for POST /api/document/parse."""

    doc_id: str
    title: str
    category: str
    doc_number: str
    page_width: int
    page_height: int
    ocr_confidence_threshold: float
    redact_pii: bool
    show_table_cells: bool
    total_regions: int
    visible_region_count: int
    filtered_out_count: int
    mean_confidence: float
    pii_entities_masked: int
    regions: List[LayoutRegion]
    extracted_json: Dict[str, Any]
    extracted_tables: List[ExtractedTable]
    audit_checks: List[AuditCheck]
    audit_summary: Dict[str, int]
    compliance_score: float


class QARequest(BaseModel):
    """Request payload for POST /api/document/qa."""

    doc_id: str
    question: str = Field(..., min_length=2, max_length=500)
    redact_pii: bool = False
    top_k: int = Field(default=3, ge=1, le=6)


class RetrievedCitation(BaseModel):
    """Scored spatial region retrieved by hybrid BM25 + semantic field ranker."""

    region_id: str
    region_type: RegionType
    label: str
    score: float
    confidence: float
    bbox: List[float]
    snippet: str


class QAResponse(BaseModel):
    """Grounded spatial QA answer with bounding-box citations and verification badge."""

    doc_id: str
    question: str
    answer: str
    cited_region_ids: List[str]
    citations: List[RetrievedCitation]
    confidence: float
    verification_badge: str
    verification_status: AuditSeverity
    verification_detail: str
    retrieval_method: str
    latency_ms: float


class ChunkItem(BaseModel):
    """Single chunk emitted by either Layout-Aware or Naive fixed-window chunking."""

    chunk_id: str
    strategy: Literal["layout_aware", "naive_fixed"]
    source_regions: List[str]
    region_types: List[str]
    char_count: int
    token_estimate: int
    preserves_table: bool
    preserves_header: bool
    cross_column_corrupted: bool
    text: str
    note: str


class ChunkingMetrics(BaseModel):
    """Quantitative metrics comparing chunking strategies."""

    chunk_count: int
    avg_tokens: float
    table_integrity_pct: float
    header_preservation_pct: float
    cross_column_corruption_pct: float
    qa_recall_at_3: float


class ChunkCompareRequest(BaseModel):
    """Request payload for POST /api/chunking/compare."""

    doc_id: str
    naive_window_chars: int = Field(default=512, ge=200, le=900)
    naive_overlap_chars: int = Field(default=64, ge=0, le=200)


class ChunkCompareResponse(BaseModel):
    """Side-by-side Layout-Aware vs Naive chunking comparison."""

    doc_id: str
    title: str
    naive_window_chars: int
    naive_overlap_chars: int
    layout_metrics: ChunkingMetrics
    naive_metrics: ChunkingMetrics
    delta_summary: Dict[str, float]
    layout_chunks: List[ChunkItem]
    naive_chunks: List[ChunkItem]
