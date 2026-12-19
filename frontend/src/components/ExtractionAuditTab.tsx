import React, { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Copy,
  Check,
  FileJson,
  ShieldCheck,
  Table2,
  XCircle,
} from "lucide-react";
import type { ParseResponse } from "../types";

interface ExtractionAuditTabProps {
  parseResult: ParseResponse;
  onJumpToRegion: (regionId: string) => void;
}

export const ExtractionAuditTab: React.FC<ExtractionAuditTabProps> = ({
  parseResult,
  onJumpToRegion,
}) => {
  const [copiedJson, setCopiedJson] = useState(false);
  const [copiedCsv, setCopiedCsv] = useState(false);

  const jsonString = JSON.stringify(parseResult.extracted_json, null, 2);

  const handleCopyJson = async () => {
    try {
      await navigator.clipboard.writeText(jsonString);
      setCopiedJson(true);
      setTimeout(() => setCopiedJson(false), 1800);
    } catch {
      setCopiedJson(true);
      setTimeout(() => setCopiedJson(false), 1800);
    }
  };

  const handleCopyCsv = async (csvText: string) => {
    try {
      await navigator.clipboard.writeText(csvText);
      setCopiedCsv(true);
      setTimeout(() => setCopiedCsv(false), 1800);
    } catch {
      setCopiedCsv(true);
      setTimeout(() => setCopiedCsv(false), 1800);
    }
  };

  return (
    <div className="tab-stack">
      {/* Audit KPI Strip */}
      <section className="kpi-grid">
        <div className="kpi-card">
          <span className="kpi-label">Compliance &amp; Integrity Score</span>
          <span className="kpi-value mono text-teal">
            {parseResult.compliance_score.toFixed(1)}%
          </span>
          <span className="kpi-hint">Deterministic cross-field verification</span>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Checks Passed</span>
          <span className="kpi-value mono text-emerald">{parseResult.audit_summary.pass}</span>
          <span className="kpi-hint">Verified exact against schema rules</span>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Warnings</span>
          <span className="kpi-value mono text-amber">{parseResult.audit_summary.warn}</span>
          <span className="kpi-hint">Governance / PII advisory items</span>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Failures / Anomalies</span>
          <span className="kpi-value mono text-rose">{parseResult.audit_summary.fail}</span>
          <span className="kpi-hint">Arithmetic, clinical, or SLA flags</span>
        </div>
      </section>

      {/* Automated Cross-Field Audit Checks */}
      <section className="panel">
        <div className="panel-header">
          <div>
            <h2 className="panel-title">
              <ShieldCheck size={16} className="inline-icon text-indigo" />
              Automated Cross-Field Integrity &amp; Compliance Audit
            </h2>
            <p className="panel-subtitle">
              Deterministic rules reconcile line-item math, biomarker thresholds, legal caps &amp; cloud totals
            </p>
          </div>
          <span className="badge badge-indigo mono">{parseResult.doc_number}</span>
        </div>

        <div className="audit-grid">
          {parseResult.audit_checks.map((chk) => (
            <div
              key={chk.check_id}
              className={`audit-card audit-card-${chk.status.toLowerCase()}`}
            >
              <div className="audit-card-head">
                <div className="audit-title-group">
                  <span className={`status-pill status-${chk.status.toLowerCase()}`}>
                    {chk.status === "PASS" && <CheckCircle2 size={13} />}
                    {chk.status === "WARN" && <AlertTriangle size={13} />}
                    {chk.status === "FAIL" && <XCircle size={13} />}
                    <span>{chk.status}</span>
                  </span>
                  <span className="mono text-xs text-muted">{chk.check_id}</span>
                  <span className="text-xs text-secondary">· {chk.category}</span>
                </div>
              </div>
              <h3 className="audit-card-title">{chk.title}</h3>
              <p className="audit-card-summary">{chk.summary}</p>
              <div className="audit-compare">
                <div className="audit-kv">
                  <span className="text-xs text-muted">Expected</span>
                  <span className="mono text-xs text-primary">{chk.expected}</span>
                </div>
                <div className="audit-kv">
                  <span className="text-xs text-muted">Observed</span>
                  <span className="mono text-xs text-amber">{chk.observed}</span>
                </div>
              </div>
              <div className="pill-bar">
                {chk.cited_regions.map((rid) => (
                  <button
                    key={rid}
                    type="button"
                    className="cited-chip mono"
                    onClick={() => onJumpToRegion(rid)}
                  >
                    Inspect [{rid}]
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Extracted Tables + Structured JSON */}
      <div className="extract-split">
        {/* Structured Table Viewer */}
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">
                <Table2 size={16} className="inline-icon text-teal" />
                Extracted Structured Table
              </h2>
              <p className="panel-subtitle">
                Cell-aligned OCR extraction with row-level anomaly highlighting &amp; CSV export
              </p>
            </div>
            {parseResult.extracted_tables[0] && (
              <button
                type="button"
                className="btn-secondary"
                onClick={() => handleCopyCsv(parseResult.extracted_tables[0].csv_export)}
              >
                {copiedCsv ? <Check size={14} /> : <Copy size={14} />}
                <span>{copiedCsv ? "CSV Copied" : "Copy CSV"}</span>
              </button>
            )}
          </div>

          {parseResult.extracted_tables.length === 0 ? (
            <p className="text-secondary text-xs">
              Table region was filtered out by the current OCR confidence threshold. Lower the threshold in Tab 1 to view extracted rows.
            </p>
          ) : (
            parseResult.extracted_tables.map((tbl) => (
              <div key={tbl.region_id} className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      {tbl.headers.map((h) => (
                        <th key={h}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {tbl.rows.map((row, rIdx) => {
                      const isFlagged = tbl.flagged_rows.includes(rIdx);
                      return (
                        <tr key={rIdx} className={isFlagged ? "row-flagged" : ""}>
                          {row.map((cell, cIdx) => {
                            const isNumericLike =
                              /^[\$\d<>.\-%+,\s]+$/.test(cell) || cIdx >= row.length - 2;
                            return (
                              <td
                                key={cIdx}
                                className={isNumericLike ? "mono nowrap" : ""}
                              >
                                {cell}
                              </td>
                            );
                          })}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ))
          )}
        </section>

        {/* Validated Structured JSON */}
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">
                <FileJson size={16} className="inline-icon text-amber" />
                Validated Pydantic JSON Payload
              </h2>
              <p className="panel-subtitle">
                {parseResult.redact_pii
                  ? "PII Redaction ACTIVE — safe for downstream RAG & analytics pipelines"
                  : "Raw schema extraction — enable PII Redaction in Tab 1 to mask sensitive fields"}
              </p>
            </div>
            <button type="button" className="btn-secondary" onClick={handleCopyJson}>
              {copiedJson ? <Check size={14} /> : <Copy size={14} />}
              <span>{copiedJson ? "Copied!" : "Copy JSON"}</span>
            </button>
          </div>
          <pre className="json-pre mono">{jsonString}</pre>
        </section>
      </div>
    </div>
  );
};
