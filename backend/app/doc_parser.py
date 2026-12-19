"""Layout-Aware OCR & Spatial Region Engine for DocVision AI.

Provides 4 enterprise document archetypes in a normalized 600x760 spatial coordinate
system ([x1, y1, x2, y2] in [0.0, 1.0]), complete with typed layout regions,
table sub-cell boxes, realistic OCR confidence scores, and PII redaction views.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, List, Optional, Tuple

from .models import DocumentSummary, LayoutRegion, TableCellBox

PAGE_WIDTH = 600
PAGE_HEIGHT = 760


def _build_table_cells(
    region_id: str,
    bbox: List[float],
    headers: List[str],
    rows: List[List[str]],
    col_weights: List[float],
    flagged_row_indices: Optional[List[int]] = None,
    base_confidence: float = 0.975,
) -> List[TableCellBox]:
    """Generate exact normalized sub-cell bounding boxes inside a TABLE region."""
    flagged_set = set(flagged_row_indices or [])
    x1, y1, x2, y2 = bbox
    pad_x = 0.012
    header_top = y1 + 0.022
    table_bottom = y2 - 0.012
    usable_w = (x2 - x1) - 2 * pad_x
    total_rows = 1 + len(rows)
    row_h = (table_bottom - header_top) / max(total_rows, 1)

    weight_sum = sum(col_weights)
    norm_weights = [w / weight_sum for w in col_weights]

    cells: List[TableCellBox] = []
    cur_x = x1 + pad_x
    for c_idx, h_text in enumerate(headers):
        cw = usable_w * norm_weights[c_idx]
        cells.append(
            TableCellBox(
                cell_id=f"{region_id}-H{c_idx}",
                row_index=0,
                col_index=c_idx,
                text=h_text,
                confidence=round(min(0.996, base_confidence + 0.012), 3),
                bbox=[
                    round(cur_x, 4),
                    round(header_top, 4),
                    round(cur_x + cw, 4),
                    round(header_top + row_h, 4),
                ],
                is_header=True,
                flagged=False,
            )
        )
        cur_x += cw

    for r_idx, row in enumerate(rows):
        cur_x = x1 + pad_x
        ry1 = header_top + (r_idx + 1) * row_h
        ry2 = ry1 + row_h
        is_flagged = r_idx in flagged_set
        for c_idx, val in enumerate(row):
            cw = usable_w * norm_weights[c_idx]
            conf = base_confidence - (0.005 * ((r_idx + c_idx) % 4))
            if is_flagged and c_idx == len(row) - 1:
                conf = 0.854
            cells.append(
                TableCellBox(
                    cell_id=f"{region_id}-R{r_idx + 1}C{c_idx}",
                    row_index=r_idx + 1,
                    col_index=c_idx,
                    text=val,
                    confidence=round(conf, 3),
                    bbox=[
                        round(cur_x, 4),
                        round(ry1, 4),
                        round(cur_x + cw, 4),
                        round(ry2, 4),
                    ],
                    is_header=False,
                    flagged=is_flagged and c_idx == len(row) - 1,
                )
            )
            cur_x += cw

    return cells


def _estimate_tokens(text: str) -> int:
    return max(4, int(round(len(text.split()) * 1.32)))


def _create_invoice_doc() -> Dict[str, Any]:
    table_bbox = [0.04, 0.315, 0.96, 0.585]
    headers = ["HS Code", "Item Description", "Qty", "Unit Price", "Line Total"]
    rows = [
        ["8542.31", "Edge AI Vision Modules (Jetson-class)", "120", "$410.00", "$49,200.00"],
        ["9002.11", "Wide-Angle Telecentric Lenses (16mm)", "120", "$185.00", "$22,200.00"],
        ["8504.40", "Industrial 48V DIN Power Supplies", "60", "$95.00", "$5,700.00"],
        ["8544.42", "Shielded PoE+ Armored Harnesses", "150", "$42.00", "$6,450.00"],
        ["8473.30", "CNC Anodized Thermal Enclosures", "60", "$140.00", "$8,400.00"],
    ]
    table_text = (
        "Customs Line-Item Schedule:\n"
        + " | ".join(headers)
        + "\n"
        + "\n".join(" | ".join(r) for r in rows)
    )
    table_cells = _build_table_cells(
        "R-04",
        table_bbox,
        headers,
        rows,
        col_weights=[1.15, 3.25, 0.72, 1.18, 1.30],
        flagged_row_indices=[3],
        base_confidence=0.976,
    )

    regions = [
        LayoutRegion(
            region_id="R-01",
            region_type="HEADER",
            label="Commercial Invoice Header",
            text=(
                "APEX GLOBAL FREIGHT & LOGISTICS LTD. — COMMERCIAL FREIGHT & CUSTOMS INVOICE\n"
                "Invoice No: INV-2026-8841 | Issue Date: 2026-03-14 | Incoterms: CIF Rotterdam | Currency: USD"
            ),
            confidence=0.994,
            bbox=[0.04, 0.03, 0.96, 0.135],
            tokens=32,
            key_values={
                "Issuer": "Apex Global Freight & Logistics Ltd.",
                "Invoice Number": "INV-2026-8841",
                "Issue Date": "2026-03-14",
                "Incoterms": "CIF Rotterdam",
                "Currency": "USD",
            },
            tags=["header", "invoice", "customs", "incoterms"],
        ),
        LayoutRegion(
            region_id="R-02",
            region_type="KEY_VALUE",
            label="Exporter / Shipper Metadata",
            text=(
                "EXPORTER / SHIPPER: Apex Global Freight & Logistics Ltd.\n"
                "Address: 18 Changi South Ave 2, Singapore 486132\n"
                "Tax ID: SG-9921048-X | Contact: ops@apexfreight.sg | Tel: +65 6402-8819"
            ),
            redacted_text=(
                "EXPORTER / SHIPPER: Apex Global Freight & Logistics Ltd.\n"
                "Address: 18 Changi South Ave 2, Singapore 486132\n"
                "Tax ID: [REDACTED_TAX_ID] | Contact: [REDACTED_EMAIL] | Tel: [REDACTED_PHONE]"
            ),
            confidence=0.981,
            bbox=[0.04, 0.155, 0.485, 0.295],
            tokens=38,
            contains_pii=True,
            pii_entities=["SG-9921048-X", "ops@apexfreight.sg", "+65 6402-8819"],
            key_values={
                "Exporter": "Apex Global Freight & Logistics Ltd.",
                "Origin": "Singapore 486132",
                "Tax ID": "SG-9921048-X",
                "Email": "ops@apexfreight.sg",
                "Phone": "+65 6402-8819",
            },
            redacted_key_values={
                "Exporter": "Apex Global Freight & Logistics Ltd.",
                "Origin": "Singapore 486132",
                "Tax ID": "[REDACTED_TAX_ID]",
                "Email": "[REDACTED_EMAIL]",
                "Phone": "[REDACTED_PHONE]",
            },
            tags=["exporter", "shipper", "tax-id", "pii"],
        ),
        LayoutRegion(
            region_id="R-03",
            region_type="KEY_VALUE",
            label="Consignee / Importer Metadata",
            text=(
                "CONSIGNEE / IMPORTER: Helios Robotics GmbH\n"
                "Address: Carl-Zeiss-Ring 14, 85737 Munich, Germany\n"
                "EORI: DE8492019442 | Attn: Elena Weber | Email: e.weber@helios-robotics.de"
            ),
            redacted_text=(
                "CONSIGNEE / IMPORTER: Helios Robotics GmbH\n"
                "Address: Carl-Zeiss-Ring 14, 85737 Munich, Germany\n"
                "EORI: [REDACTED_EORI] | Attn: [REDACTED_NAME] | Email: [REDACTED_EMAIL]"
            ),
            confidence=0.974,
            bbox=[0.515, 0.155, 0.96, 0.295],
            tokens=36,
            contains_pii=True,
            pii_entities=["DE8492019442", "Elena Weber", "e.weber@helios-robotics.de"],
            key_values={
                "Consignee": "Helios Robotics GmbH",
                "Destination": "Munich, Germany",
                "EORI": "DE8492019442",
                "Contact": "Elena Weber",
                "Email": "e.weber@helios-robotics.de",
            },
            redacted_key_values={
                "Consignee": "Helios Robotics GmbH",
                "Destination": "Munich, Germany",
                "EORI": "[REDACTED_EORI]",
                "Contact": "[REDACTED_NAME]",
                "Email": "[REDACTED_EMAIL]",
            },
            tags=["consignee", "importer", "eori", "pii"],
        ),
        LayoutRegion(
            region_id="R-04",
            region_type="TABLE",
            label="Customs Line-Item Table (5 SKUs)",
            text=table_text,
            confidence=0.964,
            bbox=table_bbox,
            tokens=_estimate_tokens(table_text),
            table_headers=headers,
            table_rows=rows,
            table_cells=table_cells,
            tags=["table", "line-items", "hs-code", "pricing", "quantity"],
        ),
        LayoutRegion(
            region_id="R-05",
            region_type="WARNING",
            label="OCR Reconciliation Flag — Line 4 Variance",
            text=(
                "OCR ARITHMETIC AUDIT WARNING (Line 4 — HS 8544.42 Shielded PoE+ Armored Harnesses): "
                "Printed line total reads $6,450.00 (OCR conf 0.854 due to thermal smudge), "
                "but Qty 150 × Unit Price $42.00 = $6,300.00 (+$150.00 overstatement)."
            ),
            confidence=0.854,
            bbox=[0.04, 0.602, 0.96, 0.692],
            tokens=44,
            key_values={
                "Flagged SKU": "HS 8544.42 (Shielded PoE+ Armored Harnesses)",
                "Printed Total": "$6,450.00",
                "Computed Total": "$6,300.00",
                "Discrepancy": "+$150.00",
            },
            tags=["warning", "ocr-mismatch", "arithmetic", "reconciliation", "discrepancy"],
        ),
        LayoutRegion(
            region_id="R-06",
            region_type="KEY_VALUE",
            label="Customs Totals & Duty Summary",
            text=(
                "Printed Merchandise Subtotal: $91,950.00 (Reconciled Subtotal: $91,800.00)\n"
                "Ocean Freight & Marine Insurance: $3,250.00\n"
                "EU Customs Duty (4.5% of printed subtotal): $4,137.75\n"
                "Printed Grand Total Due: $99,337.75 (Reconciled Due: $99,181.00)"
            ),
            confidence=0.986,
            bbox=[0.50, 0.71, 0.96, 0.855],
            tokens=44,
            key_values={
                "Printed Subtotal": "$91,950.00",
                "Reconciled Subtotal": "$91,800.00",
                "Freight & Insurance": "$3,250.00",
                "EU Customs Duty (4.5%)": "$4,137.75",
                "Printed Grand Total": "$99,337.75",
                "Reconciled Grand Total": "$99,181.00",
            },
            tags=["totals", "subtotal", "tax", "duty", "grand-total"],
        ),
        LayoutRegion(
            region_id="R-07",
            region_type="CLAUSE",
            label="Dual-Use Customs Export Declaration",
            text=(
                "EXPORT DECLARATION: We certify that goods listed under HS 8542.31–9002.11 "
                "comply with EU Dual-Use Regulation 2021/821 (non-military industrial automation). "
                "Country of Origin: Singapore / Germany. Payment Terms: Net 30 Wire."
            ),
            confidence=0.958,
            bbox=[0.04, 0.71, 0.48, 0.855],
            tokens=42,
            tags=["clause", "export", "dual-use", "compliance", "payment-terms"],
        ),
        LayoutRegion(
            region_id="R-08",
            region_type="SIGNATURE",
            label="Licensed Customs Broker Stamp",
            text=(
                "AUTHORIZED CUSTOMS BROKER: Marcus Tan (License #SG-4410) | "
                "Stamp: CLEARED FOR EXPORT — PORT OF SINGAPORE | Date: 2026-03-14"
            ),
            redacted_text=(
                "AUTHORIZED CUSTOMS BROKER: [REDACTED_NAME] (License #SG-4410) | "
                "Stamp: CLEARED FOR EXPORT — PORT OF SINGAPORE | Date: 2026-03-14"
            ),
            confidence=0.892,
            bbox=[0.04, 0.875, 0.96, 0.962],
            tokens=26,
            contains_pii=True,
            pii_entities=["Marcus Tan"],
            key_values={
                "Broker": "Marcus Tan",
                "License": "SG-4410",
                "Stamp Status": "CLEARED FOR EXPORT",
            },
            redacted_key_values={
                "Broker": "[REDACTED_NAME]",
                "License": "SG-4410",
                "Stamp Status": "CLEARED FOR EXPORT",
            },
            tags=["signature", "broker", "stamp", "cleared"],
        ),
    ]

    return {
        "doc_id": "inv-2026-8841",
        "title": "Commercial Freight & Customs Invoice (INV-2026-8841)",
        "short_title": "Customs Invoice",
        "category": "Finance & Trade OCR",
        "doc_number": "INV-2026-8841",
        "subtitle": "5-SKU international shipment with Qty × Unit Price arithmetic reconciliation audit",
        "sample_questions": [
            "Is there an arithmetic mismatch in the line-item table, and by how much?",
            "What is the printed grand total versus the reconciled total after fixing Line 4?",
            "Who are the exporter, consignee, and licensed customs broker on INV-2026-8841?",
            "What HS code and quantity apply to the Edge AI Vision Modules?",
        ],
        "regions": regions,
    }


def _create_clinical_doc() -> Dict[str, Any]:
    table_bbox = [0.04, 0.295, 0.96, 0.565]
    headers = ["Biomarker", "Result", "Unit", "Reference Range", "Flag"]
    rows = [
        ["HbA1c (Glycated Hemoglobin)", "6.8", "%", "4.0 - 5.6", "HIGH"],
        ["LDL Cholesterol (Direct)", "164", "mg/dL", "< 100", "HIGH"],
        ["TSH (Thyroid Stimulating)", "2.15", "mIU/L", "0.40 - 4.50", "NORMAL"],
        ["eGFR (CKD-EPI 2021)", "88", "mL/min/1.73m2", "> 60", "NORMAL"],
        ["hs-CRP (High-Sensitivity)", "4.6", "mg/L", "< 1.0", "CRITICAL HIGH"],
    ]
    table_text = (
        "Cardiometabolic Biomarker Panel:\n"
        + " | ".join(headers)
        + "\n"
        + "\n".join(" | ".join(r) for r in rows)
    )
    table_cells = _build_table_cells(
        "R-03",
        table_bbox,
        headers,
        rows,
        col_weights=[2.6, 0.9, 1.35, 1.5, 1.25],
        flagged_row_indices=[0, 1, 4],
        base_confidence=0.985,
    )

    regions = [
        LayoutRegion(
            region_id="R-01",
            region_type="HEADER",
            label="Pathology & Imaging Report Header",
            text=(
                "PACIFIC DIAGNOSTIC PATHOLOGY & IMAGING CENTER — CLINICAL LAB & RADIOLOGY REPORT\n"
                "Accession: LAB-2026-0492 | Collected: 2026-03-11 08:15 PST | CLIA Certified Lab"
            ),
            confidence=0.995,
            bbox=[0.04, 0.03, 0.96, 0.13],
            tokens=30,
            key_values={
                "Facility": "Pacific Diagnostic Pathology & Imaging Center",
                "Accession ID": "LAB-2026-0492",
                "Collected": "2026-03-11 08:15 PST",
                "Panel": "Comprehensive Cardiometabolic & CT Calcium",
            },
            tags=["header", "clinical", "lab", "radiology"],
        ),
        LayoutRegion(
            region_id="R-02",
            region_type="KEY_VALUE",
            label="Patient Demographics & PHI Block",
            text=(
                "PATIENT: David K. Mercer | DOB: 1978-09-22 (Age 47, M) | MRN: MRN-4829104\n"
                "SSN: ***-**-6149 | Phone: (415) 555-0194 | Ordering MD: Dr. Priya Nair, MD"
            ),
            redacted_text=(
                "PATIENT: [REDACTED_PATIENT_NAME] | DOB: [REDACTED_DOB] (Age 47, M) | MRN: [REDACTED_MRN]\n"
                "SSN: [REDACTED_SSN] | Phone: [REDACTED_PHONE] | Ordering MD: Dr. Priya Nair, MD"
            ),
            confidence=0.988,
            bbox=[0.04, 0.148, 0.96, 0.275],
            tokens=40,
            contains_pii=True,
            pii_entities=[
                "David K. Mercer",
                "1978-09-22",
                "MRN-4829104",
                "***-**-6149",
                "(415) 555-0194",
            ],
            key_values={
                "Patient Name": "David K. Mercer",
                "DOB": "1978-09-22",
                "MRN": "MRN-4829104",
                "SSN": "***-**-6149",
                "Phone": "(415) 555-0194",
                "Ordering Physician": "Dr. Priya Nair, MD",
            },
            redacted_key_values={
                "Patient Name": "[REDACTED_PATIENT_NAME]",
                "DOB": "[REDACTED_DOB]",
                "MRN": "[REDACTED_MRN]",
                "SSN": "[REDACTED_SSN]",
                "Phone": "[REDACTED_PHONE]",
                "Ordering Physician": "Dr. Priya Nair, MD",
            },
            tags=["patient", "phi", "pii", "demographics", "mrn"],
        ),
        LayoutRegion(
            region_id="R-03",
            region_type="TABLE",
            label="Structured Biomarker Reference-Range Table",
            text=table_text,
            confidence=0.982,
            bbox=table_bbox,
            tokens=_estimate_tokens(table_text),
            table_headers=headers,
            table_rows=rows,
            table_cells=table_cells,
            tags=["table", "biomarkers", "hba1c", "ldl", "tsh", "egfr", "crp"],
        ),
        LayoutRegion(
            region_id="R-04",
            region_type="WARNING",
            label="Abnormal Biomarker Clinical Alert",
            text=(
                "CLINICAL ALERT: 3 of 5 biomarkers exceed reference ranges — "
                "HbA1c 6.8% (diabetic range >= 6.5%), LDL 164 mg/dL (target < 100), "
                "and hs-CRP 4.6 mg/L (CRITICAL HIGH > 3.0 cardiovascular inflammation risk)."
            ),
            confidence=0.918,
            bbox=[0.04, 0.582, 0.96, 0.672],
            tokens=42,
            key_values={
                "Abnormal Count": "3 of 5 biomarkers",
                "Critical Flag": "hs-CRP 4.6 mg/L (> 3.0)",
                "Glycemic Status": "HbA1c 6.8% (Diabetic threshold >= 6.5%)",
            },
            tags=["warning", "abnormal", "critical", "hba1c", "ldl", "crp"],
        ),
        LayoutRegion(
            region_id="R-05",
            region_type="KEY_VALUE",
            label="Coronary CT Calcium Radiology Finding",
            text=(
                "RADIOLOGY — LOW-DOSE CHEST & CORONARY CALCIUM CT: "
                "Agatston Coronary Calcium Score: 142 (78th percentile for age/sex). "
                "Mild calcified plaque in proximal LAD; lungs clear without infiltrate or effusion."
            ),
            confidence=0.961,
            bbox=[0.04, 0.69, 0.485, 0.852],
            tokens=38,
            key_values={
                "Modality": "Low-Dose Coronary Calcium CT",
                "Agatston Score": "142 (78th percentile)",
                "Finding": "Mild calcified plaque in proximal LAD",
                "Pulmonary": "Clear, no acute infiltrate",
            },
            tags=["radiology", "ct", "agatston", "calcium", "plaque"],
        ),
        LayoutRegion(
            region_id="R-06",
            region_type="CLAUSE",
            label="Attending Physician Impression & Plan",
            text=(
                "PHYSICIAN IMPRESSION: New-onset Type 2 diabetes threshold (HbA1c 6.8%) paired with "
                "elevated LDL (164 mg/dL), hs-CRP (4.6 mg/L), and Agatston score 142 indicates elevated "
                "10-year ASCVD risk. Recommend moderate-to-high intensity statin, lifestyle intervention, "
                "and cardiology follow-up within 30 days; repeat HbA1c in 90 days."
            ),
            confidence=0.952,
            bbox=[0.515, 0.69, 0.96, 0.852],
            tokens=56,
            tags=["impression", "plan", "statin", "cardiology", "ascvd", "follow-up"],
        ),
        LayoutRegion(
            region_id="R-07",
            region_type="SIGNATURE",
            label="CLIA Electronic Pathologist Sign-Off",
            text=(
                "ELECTRONICALLY VERIFIED: Dr. Priya Nair, MD, FACP (NPI 1492837104) | "
                "CLIA #05D2049182 | Signed: 2026-03-11 14:42 PST"
            ),
            confidence=0.884,
            bbox=[0.04, 0.872, 0.96, 0.96],
            tokens=26,
            key_values={
                "Signed By": "Dr. Priya Nair, MD, FACP",
                "NPI": "1492837104",
                "CLIA ID": "05D2049182",
            },
            tags=["signature", "clia", "npi", "physician"],
        ),
    ]

    return {
        "doc_id": "lab-2026-0492",
        "title": "Clinical Lab & Radiology Diagnostic Report",
        "short_title": "Clinical Lab Report",
        "category": "Healthcare & PHI OCR",
        "doc_number": "LAB-2026-0492",
        "subtitle": "Biomarker reference-range extraction with HIPAA PHI redaction & abnormal-flag audit",
        "sample_questions": [
            "Which biomarkers are abnormal or critical high, and what are their exact values?",
            "What did the coronary calcium CT scan find, including the Agatston score?",
            "Are thyroid (TSH) and kidney function (eGFR) within normal reference ranges?",
            "What follow-up medications and timeline did the physician recommend?",
        ],
        "regions": regions,
    }


def _create_msa_doc() -> Dict[str, Any]:
    table_bbox = [0.04, 0.425, 0.96, 0.655]
    headers = ["Contract Clause", "Standard Tier", "Negotiated Term", "Risk"]
    rows = [
        ["Uptime SLA", "99.90% Monthly", "99.95% (up to 25% credit)", "LOW"],
        ["Liability Cap", "6-Month Fees", "12-Month Fees ($420,000)", "MEDIUM"],
        ["Data Residency", "US-Only Storage", "EU (Frankfurt) + US Pinning", "LOW"],
        ["Auto-Renewal", "30-Day Notice", "60-Day Opt-Out + 7% Cap", "HIGH"],
        ["IP Indemnity", "Capped at ACV", "Uncapped 3rd-Party IP", "LOW"],
    ]
    table_text = (
        "Commercial Terms & Legal Risk Matrix:\n"
        + " | ".join(headers)
        + "\n"
        + "\n".join(" | ".join(r) for r in rows)
    )
    table_cells = _build_table_cells(
        "R-05",
        table_bbox,
        headers,
        rows,
        col_weights=[1.55, 1.55, 2.35, 0.95],
        flagged_row_indices=[3],
        base_confidence=0.979,
    )

    regions = [
        LayoutRegion(
            region_id="R-01",
            region_type="HEADER",
            label="Enterprise MSA Title Header",
            text=(
                "AURORA VECTOR SYSTEMS INC. — ENTERPRISE SAAS MASTER SERVICES AGREEMENT\n"
                "Agreement ID: MSA-2026-ENT-09 | Effective: April 1, 2026 | Annual Contract Value: $420,000"
            ),
            confidence=0.996,
            bbox=[0.04, 0.03, 0.96, 0.125],
            tokens=30,
            key_values={
                "Agreement ID": "MSA-2026-ENT-09",
                "Effective Date": "2026-04-01",
                "Annual Contract Value": "$420,000",
                "Term": "12 Months (Auto-Renewing)",
            },
            tags=["header", "msa", "saas", "acv"],
        ),
        LayoutRegion(
            region_id="R-02",
            region_type="KEY_VALUE",
            label="Contracting Parties & Legal Notices",
            text=(
                "PROVIDER: Aurora Vector Systems Inc. (San Francisco, CA) | "
                "CUSTOMER: Meridian Financial Group LLC (New York, NY)\n"
                "Legal Notice Contact: Hannah Brooks, General Counsel (legal@meridianfg.com, +1 212-555-0148)"
            ),
            redacted_text=(
                "PROVIDER: Aurora Vector Systems Inc. (San Francisco, CA) | "
                "CUSTOMER: Meridian Financial Group LLC (New York, NY)\n"
                "Legal Notice Contact: [REDACTED_NAME], General Counsel ([REDACTED_EMAIL], [REDACTED_PHONE])"
            ),
            confidence=0.984,
            bbox=[0.04, 0.142, 0.96, 0.235],
            tokens=38,
            contains_pii=True,
            pii_entities=["Hannah Brooks", "legal@meridianfg.com", "+1 212-555-0148"],
            key_values={
                "Provider": "Aurora Vector Systems Inc.",
                "Customer": "Meridian Financial Group LLC",
                "Legal Contact": "Hannah Brooks",
                "Notice Email": "legal@meridianfg.com",
            },
            redacted_key_values={
                "Provider": "Aurora Vector Systems Inc.",
                "Customer": "Meridian Financial Group LLC",
                "Legal Contact": "[REDACTED_NAME]",
                "Notice Email": "[REDACTED_EMAIL]",
            },
            tags=["parties", "customer", "provider", "pii", "notices"],
        ),
        LayoutRegion(
            region_id="R-03",
            region_type="CLAUSE",
            label="Section 3 — 99.95% Production SLA",
            text=(
                "SECTION 3 (SLA): Provider guarantees 99.95% Monthly Uptime for Production APIs. "
                "Credits: 10% for <99.95%, 15% for <99.5%, and 25% for <99.0% monthly availability."
            ),
            confidence=0.972,
            bbox=[0.04, 0.252, 0.485, 0.405],
            tokens=36,
            tags=["clause", "sla", "uptime", "credits", "99.95%"],
        ),
        LayoutRegion(
            region_id="R-04",
            region_type="CLAUSE",
            label="Section 6 — EU/US Data Residency & ZDR",
            text=(
                "SECTION 6 (DATA RESIDENCY): Customer documents and vector embeddings remain pinned to "
                "EU (Frankfurt eu-central-1) and US (Virginia us-east-1) with Zero Data Retention (ZDR) "
                "for model training. SOC 2 Type II & ISO 27001 certified."
            ),
            confidence=0.969,
            bbox=[0.515, 0.252, 0.96, 0.405],
            tokens=44,
            tags=["clause", "data-residency", "eu", "us", "zdr", "soc2"],
        ),
        LayoutRegion(
            region_id="R-05",
            region_type="TABLE",
            label="Clause Hierarchy & Negotiated Risk Matrix",
            text=table_text,
            confidence=0.977,
            bbox=table_bbox,
            tokens=_estimate_tokens(table_text),
            table_headers=headers,
            table_rows=rows,
            table_cells=table_cells,
            tags=["table", "clauses", "liability", "auto-renewal", "indemnity", "risk"],
        ),
        LayoutRegion(
            region_id="R-06",
            region_type="WARNING",
            label="High-Risk Clause — 60-Day Auto-Renewal Lock",
            text=(
                "LEGAL RISK FLAG (Section 9.2 Auto-Renewal): Agreement automatically renews for 12 months "
                "($420,000 + up to 7% CPI uplift) unless written opt-out notice is delivered at least "
                "60 days prior to the April 1 anniversary date."
            ),
            confidence=0.876,
            bbox=[0.04, 0.672, 0.96, 0.758],
            tokens=44,
            key_values={
                "Risk Level": "HIGH",
                "Notice Window": "60-Day Prior Written Notice",
                "Renewal Uplift Cap": "7% CPI Cap",
            },
            tags=["warning", "risk", "auto-renewal", "60-day", "uplift"],
        ),
        LayoutRegion(
            region_id="R-07",
            region_type="CLAUSE",
            label="Section 11 — 12-Month Liability Cap & IP Indemnity",
            text=(
                "SECTION 11 (LIABILITY & IP INDEMNITY): Aggregate liability capped at 12-Month Fees ($420,000), "
                "except uncapped indemnification for third-party IP infringement and confidentiality breaches."
            ),
            confidence=0.964,
            bbox=[0.04, 0.775, 0.96, 0.858],
            tokens=34,
            tags=["clause", "liability-cap", "ip-indemnity", "uncapped", "420000"],
        ),
        LayoutRegion(
            region_id="R-08",
            region_type="SIGNATURE",
            label="Counterpart Execution Signatures",
            text=(
                "SIGNED: Marcus Vance, VP Enterprise Sales (Aurora Vector Systems) & "
                "Hannah Brooks, General Counsel (Meridian Financial Group) | Executed 2026-03-28"
            ),
            redacted_text=(
                "SIGNED: [REDACTED_NAME], VP Enterprise Sales (Aurora Vector Systems) & "
                "[REDACTED_NAME], General Counsel (Meridian Financial Group) | Executed 2026-03-28"
            ),
            confidence=0.868,
            bbox=[0.04, 0.875, 0.96, 0.96],
            tokens=28,
            contains_pii=True,
            pii_entities=["Marcus Vance", "Hannah Brooks"],
            key_values={
                "Provider Signatory": "Marcus Vance (VP Enterprise Sales)",
                "Customer Signatory": "Hannah Brooks (General Counsel)",
                "Execution Date": "2026-03-28",
            },
            redacted_key_values={
                "Provider Signatory": "[REDACTED_NAME] (VP Enterprise Sales)",
                "Customer Signatory": "[REDACTED_NAME] (General Counsel)",
                "Execution Date": "2026-03-28",
            },
            tags=["signature", "execution", "signatories"],
        ),
    ]

    return {
        "doc_id": "msa-2026-cloud",
        "title": "Enterprise SaaS Master Services Agreement (MSA)",
        "short_title": "Enterprise MSA",
        "category": "Legal & Contract Intelligence",
        "doc_number": "MSA-2026-ENT-09",
        "subtitle": "Clause hierarchy extraction with SLA, EU/US residency, liability cap & auto-renewal risk audit",
        "sample_questions": [
            "What is the highest legal risk clause in this MSA and its opt-out notice window?",
            "What is the liability cap, and are there uncapped exclusions like IP indemnity?",
            "Which cloud regions govern data residency and is Zero Data Retention guaranteed?",
            "What monthly uptime SLA and maximum service credit percentage apply?",
        ],
        "regions": regions,
    }


def _create_gpu_audit_doc() -> Dict[str, Any]:
    table_bbox = [0.04, 0.285, 0.96, 0.565]
    headers = ["Cloud / Tier", "Workload", "Fleet Spec", "Avg Util", "Q1 Spend"]
    rows = [
        ["AWS p5.48xlarge", "Multimodal Pretraining", "64x H100 80GB", "84.2%", "$542,000"],
        ["GCP a3-highgpu-8g", "VLM Fine-Tuning & RLHF", "32x H100 80GB", "76.5%", "$318,500"],
        ["Azure ND96isr_H100", "Prod Doc-OCR Serving", "24x H100 80GB", "68.1%", "$246,000"],
        ["AWS g6e.12xlarge", "Staging & Eval Benchmarks", "32x L40S 48GB", "31.8%", "$112,000"],
        ["Multi-Cloud Storage", "Dataset Lake & Checkpoints", "1.8 PB NVMe/S3", "92.0%", "$66,000"],
    ]
    table_text = (
        "Q1 2026 Multi-Cloud ML Infrastructure Spend:\n"
        + " | ".join(headers)
        + "\n"
        + "\n".join(" | ".join(r) for r in rows)
    )
    table_cells = _build_table_cells(
        "R-03",
        table_bbox,
        headers,
        rows,
        col_weights=[1.65, 2.05, 1.55, 0.90, 1.10],
        flagged_row_indices=[3],
        base_confidence=0.981,
    )

    regions = [
        LayoutRegion(
            region_id="R-01",
            region_type="HEADER",
            label="FinOps GPU Audit Header",
            text=(
                "VECTRA AI LABS — Q1 2026 ML INFRASTRUCTURE COST & GPU CLUSTER AUDIT\n"
                "Report ID: FINOPS-2026-Q1 | Period: Jan 1 – Mar 31, 2026 | Multi-Cloud Fleet: 120x H100 + 32x L40S"
            ),
            confidence=0.995,
            bbox=[0.04, 0.03, 0.96, 0.128],
            tokens=34,
            key_values={
                "Organization": "Vectra AI Labs",
                "Report ID": "FINOPS-2026-Q1",
                "Period": "Q1 2026 (Jan–Mar)",
                "GPU Fleet": "120x H100 80GB + 32x L40S 48GB",
            },
            tags=["header", "finops", "gpu", "h100", "audit"],
        ),
        LayoutRegion(
            region_id="R-02",
            region_type="KEY_VALUE",
            label="Executive Cluster Utilization & Cost KPIs",
            text=(
                "TOTAL Q1 ML SPEND: $1,284,500 | Blended H100 SM Utilization: 71.4%\n"
                "Idle Reservation Waste: $118,400 (9.2%) | Serving Cost: $0.42 per 1M Output Tokens"
            ),
            confidence=0.989,
            bbox=[0.04, 0.146, 0.96, 0.265],
            tokens=34,
            key_values={
                "Total Q1 Spend": "$1,284,500",
                "H100 SM Utilization": "71.4%",
                "Idle Waste": "$118,400 (9.2%)",
                "Cost / 1M Tokens": "$0.42",
            },
            tags=["kpi", "spend", "utilization", "waste", "h100"],
        ),
        LayoutRegion(
            region_id="R-03",
            region_type="TABLE",
            label="AWS / GCP / Azure GPU Spend Breakdown",
            text=table_text,
            confidence=0.978,
            bbox=table_bbox,
            tokens=_estimate_tokens(table_text),
            table_headers=headers,
            table_rows=rows,
            table_cells=table_cells,
            tags=["table", "aws", "gcp", "azure", "spend", "utilization", "l40s"],
        ),
        LayoutRegion(
            region_id="R-04",
            region_type="WARNING",
            label="Cluster Utilization & Egress Anomaly Footnote",
            text=(
                "ANOMALY FOOTNOTE: AWS g6e.12xlarge Staging Fleet (32x L40S) averaged only 31.8% "
                "utilization across 744 hrs/mo ($76,384 avoidable overnight idle burn). "
                "Cross-region checkpoint S3 egress spiked +$19,200 in February."
            ),
            confidence=0.862,
            bbox=[0.04, 0.582, 0.96, 0.678],
            tokens=44,
            key_values={
                "Underutilized Pool": "AWS g6e.12xlarge Staging (31.8% util)",
                "Avoidable Burn": "$76,384 / quarter",
                "Egress Spike": "+$19,200 (Feb cross-region sync)",
            },
            tags=["warning", "anomaly", "idle", "egress", "g6e", "31.8%"],
        ),
        LayoutRegion(
            region_id="R-05",
            region_type="KEY_VALUE",
            label="Q2 Optimization & Savings Forecast",
            text=(
                "SAVINGS PLAN: Auto-scaling staging pools + Spot fallback + FP8 KV-cache quantization "
                "projects $94,500/quarter savings ($378,000 annualized), lifting blended H100 utilization to 83.0%."
            ),
            confidence=0.967,
            bbox=[0.04, 0.696, 0.485, 0.855],
            tokens=34,
            key_values={
                "Quarterly Savings": "$94,500",
                "Annualized Savings": "$378,000",
                "Target H100 Util": "83.0%",
                "Levers": "Idle Reaper + Spot + FP8 KV-Cache",
            },
            tags=["savings", "optimization", "fp8", "spot", "forecast"],
        ),
        LayoutRegion(
            region_id="R-06",
            region_type="CLAUSE",
            label="FinOps Governance & Reaper Mandate",
            text=(
                "GOVERNANCE MANDATE: Effective April 15, 2026, all non-production GPU clusters enforce "
                "a 4-hour idle auto-reaper policy, and cross-region checkpoint replication requires "
                "VP ML Infrastructure written approval."
            ),
            confidence=0.955,
            bbox=[0.515, 0.696, 0.96, 0.855],
            tokens=36,
            tags=["clause", "governance", "policy", "reaper"],
        ),
        LayoutRegion(
            region_id="R-07",
            region_type="SIGNATURE",
            label="CFO & VP Infrastructure Sign-Off",
            text=(
                "APPROVED: Claire Chen, Chief Financial Officer (c.chen@vectra-ai.io) & "
                "Rohan Patel, VP ML Infrastructure | Audit Closed: 2026-04-03"
            ),
            redacted_text=(
                "APPROVED: [REDACTED_NAME], Chief Financial Officer ([REDACTED_EMAIL]) & "
                "[REDACTED_NAME], VP ML Infrastructure | Audit Closed: 2026-04-03"
            ),
            confidence=0.895,
            bbox=[0.04, 0.875, 0.96, 0.96],
            tokens=26,
            contains_pii=True,
            pii_entities=["Claire Chen", "c.chen@vectra-ai.io", "Rohan Patel"],
            key_values={
                "CFO": "Claire Chen",
                "CFO Email": "c.chen@vectra-ai.io",
                "VP ML Infra": "Rohan Patel",
            },
            redacted_key_values={
                "CFO": "[REDACTED_NAME]",
                "CFO Email": "[REDACTED_EMAIL]",
                "VP ML Infra": "[REDACTED_NAME]",
            },
            tags=["signature", "cfo", "approval", "pii"],
        ),
    ]

    return {
        "doc_id": "gpu-2026-q1",
        "title": "Quarterly ML Infrastructure Cost & GPU Audit",
        "short_title": "GPU FinOps Audit",
        "category": "Cloud & ML FinOps OCR",
        "doc_number": "FINOPS-2026-Q1",
        "subtitle": "Multi-cloud AWS/GCP/Azure GPU spend reconciliation, H100 utilization KPIs & anomaly audit",
        "sample_questions": [
            "Which GPU cluster has the worst utilization anomaly and how much idle burn did it cause?",
            "Does the sum of the 5 rows in the multi-cloud spend table equal the reported $1,284,500 total?",
            "How much annualized savings does the Q2 optimization plan project and via which levers?",
            "What is AWS p5.48xlarge pretraining spend compared to GCP and Azure H100 pools?",
        ],
        "regions": regions,
    }


DOCUMENT_STORE: Dict[str, Dict[str, Any]] = {
    doc["doc_id"]: doc
    for doc in [
        _create_invoice_doc(),
        _create_clinical_doc(),
        _create_msa_doc(),
        _create_gpu_audit_doc(),
    ]
}


def get_document_raw(doc_id: str) -> Dict[str, Any]:
    """Return raw document definition or raise KeyError if unknown."""
    if doc_id not in DOCUMENT_STORE:
        raise KeyError(f"Unknown document id: {doc_id}")
    return DOCUMENT_STORE[doc_id]


def apply_pii_view(region: LayoutRegion, redact_pii: bool) -> LayoutRegion:
    """Return a copy of a region with PII redacted when requested."""
    copy_reg = deepcopy(region)
    if redact_pii and copy_reg.contains_pii:
        if copy_reg.redacted_text:
            copy_reg.text = copy_reg.redacted_text
        if copy_reg.redacted_key_values:
            copy_reg.key_values = dict(copy_reg.redacted_key_values)
    return copy_reg


def list_documents() -> List[DocumentSummary]:
    """Return summary metadata + full regions for all 4 documents."""
    summaries: List[DocumentSummary] = []
    for doc in DOCUMENT_STORE.values():
        regions: List[LayoutRegion] = doc["regions"]
        mean_conf = round(sum(r.confidence for r in regions) / len(regions), 4)
        summaries.append(
            DocumentSummary(
                doc_id=doc["doc_id"],
                title=doc["title"],
                short_title=doc["short_title"],
                category=doc["category"],
                doc_number=doc["doc_number"],
                subtitle=doc["subtitle"],
                page_width=PAGE_WIDTH,
                page_height=PAGE_HEIGHT,
                region_count=len(regions),
                mean_confidence=mean_conf,
                pii_region_count=sum(1 for r in regions if r.contains_pii),
                warning_count=sum(1 for r in regions if r.region_type == "WARNING"),
                sample_questions=list(doc["sample_questions"]),
                regions=[deepcopy(r) for r in regions],
            )
        )
    return summaries


def filter_and_prepare_regions(
    doc_id: str,
    ocr_confidence_threshold: float = 0.80,
    redact_pii: bool = False,
    show_table_cells: bool = True,
) -> Tuple[Dict[str, Any], List[LayoutRegion], int, int]:
    """Filter regions by OCR confidence threshold and apply PII redaction / cell toggles."""
    doc = get_document_raw(doc_id)
    all_regions: List[LayoutRegion] = doc["regions"]
    visible: List[LayoutRegion] = []
    pii_masked = 0

    for reg in all_regions:
        if reg.confidence < ocr_confidence_threshold:
            continue
        prepared = apply_pii_view(reg, redact_pii=redact_pii)
        if redact_pii and prepared.contains_pii:
            pii_masked += len(prepared.pii_entities)
        if not show_table_cells:
            prepared.table_cells = []
        visible.append(prepared)

    filtered_out = len(all_regions) - len(visible)
    return doc, visible, filtered_out, pii_masked
