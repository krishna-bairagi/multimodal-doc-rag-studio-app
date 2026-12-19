"""FastAPI application for DocVision AI — Multimodal Document OCR & Grounded Visual QA Studio."""

from __future__ import annotations

from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .doc_parser import (
    PAGE_HEIGHT,
    PAGE_WIDTH,
    filter_and_prepare_regions,
    list_documents,
)
from .doc_qa import answer_document_question
from .extractor import (
    build_extracted_json,
    compare_chunking_strategies,
    extract_tables,
    run_audit_checks,
)
from .models import (
    ChunkCompareRequest,
    ChunkCompareResponse,
    DocumentSummary,
    ParseRequest,
    ParseResponse,
    QARequest,
    QAResponse,
)

app = FastAPI(
    title="DocVision AI — Multimodal Document OCR, Table Extractor & Grounded Visual QA Studio",
    version="1.0.0",
    description=(
        "Layout-aware OCR spatial region parser, structured JSON/CSV extractor, "
        "automated cross-field reconciliation auditor, and citation-grounded visual QA engine."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict:
    """Service health & corpus readiness check."""
    docs = list_documents()
    return {
        "status": "ok",
        "service": "docvision-ai",
        "version": "1.0.0",
        "documents_loaded": len(docs),
        "total_layout_regions": sum(d.region_count for d in docs),
    }


@app.get("/api/documents", response_model=List[DocumentSummary])
def get_documents() -> List[DocumentSummary]:
    """Return all 4 enterprise documents with layout regions and sample QA prompts."""
    return list_documents()


@app.post("/api/document/parse", response_model=ParseResponse)
def parse_document(req: ParseRequest) -> ParseResponse:
    """Parse a document with confidence filtering, PII redaction, table extraction, and audit checks."""
    try:
        doc, visible_regions, filtered_out, pii_masked = filter_and_prepare_regions(
            doc_id=req.doc_id,
            ocr_confidence_threshold=req.ocr_confidence_threshold,
            redact_pii=req.redact_pii,
            show_table_cells=req.show_table_cells,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    all_regions = doc["regions"]
    mean_conf = (
        round(sum(r.confidence for r in visible_regions) / len(visible_regions), 4)
        if visible_regions
        else 0.0
    )
    extracted_json = build_extracted_json(req.doc_id, redact_pii=req.redact_pii)
    tables = extract_tables(visible_regions)
    audit_checks, audit_summary, compliance_score = run_audit_checks(
        req.doc_id,
        redact_pii=req.redact_pii,
    )

    return ParseResponse(
        doc_id=doc["doc_id"],
        title=doc["title"],
        category=doc["category"],
        doc_number=doc["doc_number"],
        page_width=PAGE_WIDTH,
        page_height=PAGE_HEIGHT,
        ocr_confidence_threshold=req.ocr_confidence_threshold,
        redact_pii=req.redact_pii,
        show_table_cells=req.show_table_cells,
        total_regions=len(all_regions),
        visible_region_count=len(visible_regions),
        filtered_out_count=filtered_out,
        mean_confidence=mean_conf,
        pii_entities_masked=pii_masked,
        regions=visible_regions,
        extracted_json=extracted_json,
        extracted_tables=tables,
        audit_checks=audit_checks,
        audit_summary=audit_summary,
        compliance_score=compliance_score,
    )


@app.post("/api/document/qa", response_model=QAResponse)
def document_qa(req: QARequest) -> QAResponse:
    """Answer a natural-language question grounded to spatial bounding-box region IDs."""
    try:
        return answer_document_question(
            doc_id=req.doc_id,
            question=req.question,
            redact_pii=req.redact_pii,
            top_k=req.top_k,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/chunking/compare", response_model=ChunkCompareResponse)
def chunking_compare(req: ChunkCompareRequest) -> ChunkCompareResponse:
    """Compare Layout-Aware semantic block chunking against Naive fixed-window chunking."""
    try:
        return compare_chunking_strategies(
            doc_id=req.doc_id,
            naive_window_chars=req.naive_window_chars,
            naive_overlap_chars=req.naive_overlap_chars,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
