"""Comprehensive test suite for DocVision AI backend and Vercel serverless entrypoint."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.doc_parser import DOCUMENT_STORE, PAGE_HEIGHT, PAGE_WIDTH, filter_and_prepare_regions, list_documents
from app.doc_qa import answer_document_question
from app.extractor import build_extracted_json, compare_chunking_strategies, run_audit_checks
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "docvision-ai"
    assert body["documents_loaded"] == 4
    assert body["total_layout_regions"] >= 28


def test_list_documents_returns_all_four_archetypes():
    res = client.get("/api/documents")
    assert res.status_code == 200
    docs = res.json()
    assert len(docs) == 4
    doc_ids = {d["doc_id"] for d in docs}
    assert doc_ids == {
        "inv-2026-8841",
        "lab-2026-0492",
        "msa-2026-cloud",
        "gpu-2026-q1",
    }
    for d in docs:
        assert d["page_width"] == PAGE_WIDTH == 600
        assert d["page_height"] == PAGE_HEIGHT == 760
        assert len(d["sample_questions"]) == 4
        assert d["warning_count"] >= 1


@pytest.mark.parametrize("doc_id", list(DOCUMENT_STORE.keys()))
def test_normalized_bounding_boxes_and_table_cells(doc_id: str):
    doc = DOCUMENT_STORE[doc_id]
    regions = doc["regions"]
    assert len(regions) >= 7
    table_count = 0
    for reg in regions:
        x1, y1, x2, y2 = reg.bbox
        assert 0.0 <= x1 < x2 <= 1.0
        assert 0.0 <= y1 < y2 <= 1.0
        assert 0.80 <= reg.confidence <= 1.0
        if reg.region_type == "TABLE":
            table_count += 1
            assert len(reg.table_headers) >= 4
            assert len(reg.table_rows) == 5
            # 1 header row + 5 data rows = 6 rows of cells
            assert len(reg.table_cells) == 6 * len(reg.table_headers)
            for cell in reg.table_cells:
                cx1, cy1, cx2, cy2 = cell.bbox
                assert x1 <= cx1 < cx2 <= x2 + 1e-4
                assert y1 <= cy1 < cy2 <= y2 + 1e-4
    assert table_count == 1


def test_confidence_threshold_filtering():
    _, all_vis, filtered_low, _ = filter_and_prepare_regions("inv-2026-8841", ocr_confidence_threshold=0.80)
    _, mid_vis, filtered_mid, _ = filter_and_prepare_regions("inv-2026-8841", ocr_confidence_threshold=0.90)
    _, hi_vis, filtered_hi, _ = filter_and_prepare_regions("inv-2026-8841", ocr_confidence_threshold=0.98)

    assert filtered_low == 0
    assert len(all_vis) == 8
    # R-05 (0.854) and R-08 (0.892) should be filtered out at 0.90
    assert filtered_mid == 2
    assert all(r.confidence >= 0.90 for r in mid_vis)
    assert len(hi_vis) < len(mid_vis)
    assert filtered_hi > filtered_mid


def test_show_table_cells_toggle():
    res_on = client.post(
        "/api/document/parse",
        json={"doc_id": "inv-2026-8841", "ocr_confidence_threshold": 0.80, "show_table_cells": True},
    )
    res_off = client.post(
        "/api/document/parse",
        json={"doc_id": "inv-2026-8841", "ocr_confidence_threshold": 0.80, "show_table_cells": False},
    )
    assert res_on.status_code == 200 and res_off.status_code == 200
    tbl_on = next(r for r in res_on.json()["regions"] if r["region_type"] == "TABLE")
    tbl_off = next(r for r in res_off.json()["regions"] if r["region_type"] == "TABLE")
    assert len(tbl_on["table_cells"]) == 30
    assert len(tbl_off["table_cells"]) == 0


def test_clinical_phi_redaction_masks_patient_identifiers():
    res_unmasked = client.post(
        "/api/document/parse",
        json={"doc_id": "lab-2026-0492", "redact_pii": False},
    )
    res_masked = client.post(
        "/api/document/parse",
        json={"doc_id": "lab-2026-0492", "redact_pii": True},
    )
    assert res_unmasked.status_code == 200 and res_masked.status_code == 200

    unmasked_body = res_unmasked.json()
    masked_body = res_masked.json()

    assert unmasked_body["pii_entities_masked"] == 0
    assert masked_body["pii_entities_masked"] == 5

    r02_raw = next(r for r in unmasked_body["regions"] if r["region_id"] == "R-02")
    r02_red = next(r for r in masked_body["regions"] if r["region_id"] == "R-02")

    assert "David K. Mercer" in r02_raw["text"]
    assert "MRN-4829104" in r02_raw["text"]
    assert "David K. Mercer" not in r02_red["text"]
    assert "MRN-4829104" not in r02_red["text"]
    assert "[REDACTED_PATIENT_NAME]" in r02_red["text"]
    assert masked_body["extracted_json"]["patient"]["Patient Name"] == "[REDACTED_PATIENT_NAME]"

    # HIPAA compliance check transitions from WARN to PASS when redaction is enabled
    chk_raw = next(c for c in unmasked_body["audit_checks"] if c["check_id"] == "LAB-CHK-02")
    chk_red = next(c for c in masked_body["audit_checks"] if c["check_id"] == "LAB-CHK-02")
    assert chk_raw["status"] == "WARN"
    assert chk_red["status"] == "PASS"


def test_invoice_pii_redaction_masks_tax_eori_and_broker():
    parsed = client.post(
        "/api/document/parse",
        json={"doc_id": "inv-2026-8841", "redact_pii": True},
    ).json()
    assert parsed["pii_entities_masked"] == 7
    assert parsed["extracted_json"]["exporter"]["Tax ID"] == "[REDACTED_TAX_ID]"
    assert parsed["extracted_json"]["consignee"]["EORI"] == "[REDACTED_EORI]"
    assert parsed["extracted_json"]["customs_broker"]["Broker"] == "[REDACTED_NAME]"


def test_invoice_arithmetic_audit_detects_line4_discrepancy():
    checks, summary, _ = run_audit_checks("inv-2026-8841", redact_pii=False)
    arith = next(c for c in checks if c.check_id == "INV-CHK-01")
    assert arith.status == "FAIL"
    assert "$6,450.00" in arith.observed
    assert "$6,300.00" in arith.expected
    assert "R-04" in arith.cited_regions and "R-05" in arith.cited_regions
    assert summary["fail"] == 1

    payload = build_extracted_json("inv-2026-8841")
    assert payload["financials"]["printed_subtotal_usd"] == 91950.0
    assert payload["financials"]["reconciled_subtotal_usd"] == 91800.0
    assert payload["financials"]["line_variance_usd"] == 150.0
    assert payload["line_items"][3]["reconciled"] is False


def test_clinical_audit_flags_critical_crp_and_abnormal_biomarkers():
    checks, _, _ = run_audit_checks("lab-2026-0492")
    crit = next(c for c in checks if c.check_id == "LAB-CHK-01")
    assert crit.status == "FAIL"
    assert "4.6" in crit.observed
    assert "6.8%" in crit.observed
    payload = build_extracted_json("lab-2026-0492")
    assert payload["abnormal_count"] == 3


def test_msa_audit_flags_auto_renewal_and_verifies_residency():
    checks, _, _ = run_audit_checks("msa-2026-cloud")
    renew = next(c for c in checks if c.check_id == "MSA-CHK-01")
    residency = next(c for c in checks if c.check_id == "MSA-CHK-03")
    assert renew.status == "FAIL"
    assert "60-day" in renew.observed.lower()
    assert residency.status == "PASS"
    assert "ZDR" in residency.observed


def test_gpu_audit_reconciles_spend_and_flags_staging_utilization():
    checks, _, _ = run_audit_checks("gpu-2026-q1")
    sum_chk = next(c for c in checks if c.check_id == "GPU-CHK-01")
    util_chk = next(c for c in checks if c.check_id == "GPU-CHK-02")
    assert sum_chk.status == "PASS"
    assert "$1,284,500.00" in sum_chk.observed
    assert util_chk.status == "FAIL"
    assert "31.8%" in util_chk.observed


def test_qa_invoice_arithmetic_returns_exact_citations():
    qa = answer_document_question(
        "inv-2026-8841",
        "Is there an arithmetic mismatch in the line-item table, and by how much?",
    )
    assert "R-04" in qa.cited_region_ids
    assert "R-05" in qa.cited_region_ids
    assert "$150.00" in qa.answer
    assert qa.verification_status == "FAIL"
    assert len(qa.citations) >= 2


def test_qa_clinical_abnormal_biomarkers_citations():
    qa = answer_document_question(
        "lab-2026-0492",
        "Which biomarkers are abnormal or critical high, and what are their exact values?",
    )
    assert "R-03" in qa.cited_region_ids
    assert "R-04" in qa.cited_region_ids
    assert "6.8%" in qa.answer
    assert "164" in qa.answer
    assert "4.6" in qa.answer


def test_qa_clinical_respects_phi_redaction():
    qa_redacted = answer_document_question(
        "lab-2026-0492",
        "What is the patient name and MRN?",
        redact_pii=True,
    )
    assert "David K. Mercer" not in qa_redacted.answer
    assert "MRN-4829104" not in qa_redacted.answer
    assert "[REDACTED_PATIENT_NAME]" in qa_redacted.answer
    assert qa_redacted.cited_region_ids == ["R-02"]


def test_qa_msa_risk_clause_and_residency():
    qa_risk = answer_document_question(
        "msa-2026-cloud",
        "What is the highest legal risk clause in this MSA and its opt-out notice window?",
    )
    assert "R-06" in qa_risk.cited_region_ids
    assert "60-day" in qa_risk.answer.lower()

    qa_res = answer_document_question(
        "msa-2026-cloud",
        "Which cloud regions govern data residency and is Zero Data Retention guaranteed?",
    )
    assert "R-04" in qa_res.cited_region_ids
    assert "Frankfurt" in qa_res.answer
    assert "Zero Data Retention" in qa_res.answer


def test_qa_gpu_anomaly_and_savings():
    qa_anom = answer_document_question(
        "gpu-2026-q1",
        "Which GPU cluster has the worst utilization anomaly and how much idle burn did it cause?",
    )
    assert "R-04" in qa_anom.cited_region_ids
    assert "31.8%" in qa_anom.answer
    assert "$76,384" in qa_anom.answer

    qa_sav = answer_document_question(
        "gpu-2026-q1",
        "How much annualized savings does the Q2 optimization plan project?",
    )
    assert "R-05" in qa_sav.cited_region_ids
    assert "$378,000" in qa_sav.answer


def test_qa_freeform_fallback_query_returns_grounded_citations():
    qa = answer_document_question("inv-2026-8841", "What are the payment terms and dual-use regulation?")
    assert len(qa.cited_region_ids) >= 1
    assert "R-07" in qa.cited_region_ids
    assert qa.confidence > 0.80


@pytest.mark.parametrize("doc_id", list(DOCUMENT_STORE.keys()))
def test_chunking_comparison_layout_outperforms_naive(doc_id: str):
    cmp = compare_chunking_strategies(doc_id, naive_window_chars=512, naive_overlap_chars=64)
    assert cmp.layout_metrics.table_integrity_pct == 100.0
    assert cmp.layout_metrics.header_preservation_pct == 100.0
    assert cmp.layout_metrics.cross_column_corruption_pct == 0.0
    assert cmp.layout_metrics.qa_recall_at_3 > cmp.naive_metrics.qa_recall_at_3
    assert cmp.naive_metrics.table_integrity_pct < 100.0
    assert len(cmp.layout_chunks) == len(DOCUMENT_STORE[doc_id]["regions"])
    assert len(cmp.naive_chunks) >= 2


def test_chunking_endpoint_and_custom_window():
    res = client.post(
        "/api/chunking/compare",
        json={"doc_id": "inv-2026-8841", "naive_window_chars": 380, "naive_overlap_chars": 40},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["naive_window_chars"] == 380
    assert body["delta_summary"]["recall_at_3_gain_pts"] > 0
    assert body["naive_metrics"]["cross_column_corruption_pct"] > 0


def test_api_qa_and_csv_export():
    parse_res = client.post("/api/document/parse", json={"doc_id": "gpu-2026-q1"})
    assert parse_res.status_code == 200
    tables = parse_res.json()["extracted_tables"]
    assert len(tables) == 1
    assert "AWS p5.48xlarge" in tables[0]["csv_export"]
    assert 3 in tables[0]["flagged_rows"]

    qa_res = client.post(
        "/api/document/qa",
        json={
            "doc_id": "gpu-2026-q1",
            "question": "Does the sum of the 5 rows equal $1,284,500?",
        },
    )
    assert qa_res.status_code == 200
    assert "R-03" in qa_res.json()["cited_region_ids"]


def test_unknown_document_returns_404():
    assert client.post("/api/document/parse", json={"doc_id": "does-not-exist"}).status_code == 404
    assert (
        client.post(
            "/api/document/qa",
            json={"doc_id": "does-not-exist", "question": "test?"},
        ).status_code
        == 404
    )
    assert client.post("/api/chunking/compare", json={"doc_id": "does-not-exist"}).status_code == 404


def test_vercel_api_index_entrypoint():
    spec = importlib.util.spec_from_file_location("vercel_api_index", ROOT_DIR / "api" / "index.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    vercel_client = TestClient(module.app)

    health = vercel_client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    dist_index = ROOT_DIR / "frontend" / "dist" / "index.html"
    if dist_index.is_file():
        root_res = vercel_client.get("/")
        assert root_res.status_code == 200
        assert "DocVision AI" in root_res.text
