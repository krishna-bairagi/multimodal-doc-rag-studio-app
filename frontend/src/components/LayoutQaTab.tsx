import React, { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Eye,
  EyeOff,
  Grid3X3,
  Layers,
  ScanSearch,
  Send,
  Shield,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import type {
  DocumentSummary,
  LayoutRegion,
  ParseResponse,
  QAResponse,
  RegionType,
} from "../types";
import { DocumentCanvas, REGION_COLORS } from "./DocumentCanvas";

interface LayoutQaTabProps {
  docSummary: DocumentSummary;
  parseResult: ParseResponse;
  qaResult: QAResponse | null;
  qaLoading: boolean;
  ocrThreshold: number;
  redactPii: boolean;
  showTableCells: boolean;
  selectedRegionId: string | null;
  onChangeThreshold: (val: number) => void;
  onToggleRedactPii: () => void;
  onToggleTableCells: () => void;
  onSelectRegion: (regionId: string) => void;
  onAskQuestion: (question: string) => void;
}

const ALL_TYPES: RegionType[] = [
  "HEADER",
  "KEY_VALUE",
  "TABLE",
  "CLAUSE",
  "WARNING",
  "SIGNATURE",
];

export const LayoutQaTab: React.FC<LayoutQaTabProps> = ({
  docSummary,
  parseResult,
  qaResult,
  qaLoading,
  ocrThreshold,
  redactPii,
  showTableCells,
  selectedRegionId,
  onChangeThreshold,
  onToggleRedactPii,
  onToggleTableCells,
  onSelectRegion,
  onAskQuestion,
}) => {
  const [questionInput, setQuestionInput] = useState("");
  const [showBoundingBoxes, setShowBoundingBoxes] = useState(true);
  const [enabledTypes, setEnabledTypes] = useState<Record<RegionType, boolean>>({
    HEADER: true,
    KEY_VALUE: true,
    TABLE: true,
    CLAUSE: true,
    WARNING: true,
    SIGNATURE: true,
  });

  const citedIds = qaResult?.cited_region_ids ?? [];
  const selectedRegion: LayoutRegion | undefined =
    parseResult.regions.find((r) => r.region_id === selectedRegionId) ??
    parseResult.regions[0];

  const handleToggleType = (t: RegionType) => {
    setEnabledTypes((prev) => ({ ...prev, [t]: !prev[t] }));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = questionInput.trim();
    if (!trimmed) return;
    onAskQuestion(trimmed);
  };

  return (
    <div className="tab-stack">
      {/* Layer & OCR Controls Bar */}
      <section className="panel controls-panel">
        <div className="controls-row">
          <div className="slider-group">
            <label htmlFor="ocr-threshold" className="control-label">
              <ScanSearch size={14} className="inline-icon text-teal" />
              OCR Confidence Threshold:{" "}
              <span className="mono text-teal font-semibold">
                {(ocrThreshold * 100).toFixed(0)}%
              </span>
            </label>
            <input
              id="ocr-threshold"
              type="range"
              min={0.8}
              max={0.98}
              step={0.01}
              value={ocrThreshold}
              onChange={(e) => onChangeThreshold(parseFloat(e.target.value))}
              className="range-slider"
            />
            <span className="text-xs text-muted mono">
              {parseResult.visible_region_count}/{parseResult.total_regions} boxes active
              {parseResult.filtered_out_count > 0
                ? ` (${parseResult.filtered_out_count} filtered)`
                : ""}
            </span>
          </div>

          <div className="toggle-pill-bar">
            <button
              type="button"
              className={`toggle-btn ${redactPii ? "toggle-btn-amber" : ""}`}
              onClick={onToggleRedactPii}
              data-testid="pii-redaction-toggle"
            >
              {redactPii ? <Shield size={14} /> : <ShieldAlert size={14} />}
              <span>
                PII Redaction: {redactPii ? `ON (${parseResult.pii_entities_masked} masked)` : "OFF"}
              </span>
            </button>

            <button
              type="button"
              className={`toggle-btn ${showTableCells ? "toggle-btn-teal" : ""}`}
              onClick={onToggleTableCells}
            >
              <Grid3X3 size={14} />
              <span>Table Cells: {showTableCells ? "ON" : "OFF"}</span>
            </button>

            <button
              type="button"
              className={`toggle-btn ${showBoundingBoxes ? "toggle-btn-indigo" : ""}`}
              onClick={() => setShowBoundingBoxes((v) => !v)}
            >
              {showBoundingBoxes ? <Eye size={14} /> : <EyeOff size={14} />}
              <span>Boxes: {showBoundingBoxes ? "Visible" : "Hidden"}</span>
            </button>
          </div>
        </div>

        {/* Region Type Filter Chips */}
        <div className="pill-bar">
          <span className="text-xs text-muted font-medium">
            <Layers size={13} className="inline-icon" />
            Layout Classes:
          </span>
          {ALL_TYPES.map((rt) => {
            const active = enabledTypes[rt];
            const color = REGION_COLORS[rt].stroke;
            return (
              <button
                key={rt}
                type="button"
                className={`region-chip ${active ? "region-chip-active" : ""}`}
                onClick={() => handleToggleType(rt)}
                style={{
                  borderColor: active ? color : undefined,
                  color: active ? "#f8fafc" : undefined,
                }}
              >
                <span className="dot" style={{ background: color }} />
                <span className="mono">{rt}</span>
              </button>
            );
          })}
        </div>
      </section>

      {/* Main Split: SVG Document Canvas + Visual QA & Region Inspector */}
      <div className="studio-split">
        {/* Left: Interactive 600x760 SVG Canvas */}
        <section className="panel canvas-panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Interactive OCR Layout Canvas</h2>
              <p className="panel-subtitle">
                Click any bounding box to inspect OCR confidence, coordinates &amp; extracted text
              </p>
            </div>
            <span className="badge badge-indigo mono">
              {parseResult.page_width}×{parseResult.page_height} SVG
            </span>
          </div>

          <DocumentCanvas
            docNumber={parseResult.doc_number}
            title={parseResult.title}
            pageWidth={parseResult.page_width}
            pageHeight={parseResult.page_height}
            allRegions={docSummary.regions}
            visibleRegions={parseResult.regions}
            enabledTypes={enabledTypes}
            showBoundingBoxes={showBoundingBoxes}
            showTableCells={showTableCells}
            redactPii={redactPii}
            selectedRegionId={selectedRegion?.region_id ?? null}
            citedRegionIds={citedIds}
            onSelectRegion={onSelectRegion}
          />
        </section>

        {/* Right: Spatial Citation-Grounded Visual QA + Region Inspector */}
        <div className="side-stack">
          {/* Spatial Visual QA Panel */}
          <section className="panel qa-panel">
            <div className="panel-header">
              <div>
                <h2 className="panel-title">
                  <Sparkles size={16} className="inline-icon text-teal" />
                  Spatial Citation-Grounded Visual QA
                </h2>
                <p className="panel-subtitle">
                  Hybrid BM25 + field reranker grounds answers directly to glowing SVG bounding boxes
                </p>
              </div>
              {qaResult && (
                <span className="badge badge-teal mono">
                  {qaResult.latency_ms.toFixed(1)} ms
                </span>
              )}
            </div>

            {/* One-click Sample Questions */}
            <div className="sample-questions">
              {docSummary.sample_questions.map((sq, idx) => (
                <button
                  key={idx}
                  type="button"
                  className="sample-q-btn"
                  onClick={() => {
                    setQuestionInput(sq);
                    onAskQuestion(sq);
                  }}
                  disabled={qaLoading}
                >
                  {sq}
                </button>
              ))}
            </div>

            {/* Free-form QA Form */}
            <form onSubmit={handleSubmit} className="qa-form">
              <input
                type="text"
                className="qa-input"
                placeholder="Ask any question about totals, clauses, biomarkers, or anomalies..."
                value={questionInput}
                onChange={(e) => setQuestionInput(e.target.value)}
                aria-label="Ask a spatial document question"
              />
              <button
                type="submit"
                className="btn-primary shrink-0"
                disabled={qaLoading || questionInput.trim().length < 2}
              >
                <Send size={14} />
                <span>{qaLoading ? "Querying..." : "Ask QA"}</span>
              </button>
            </form>

            {/* Grounded QA Response */}
            {qaResult && (
              <div className="qa-answer-card" data-testid="qa-answer-card">
                <div className="qa-answer-top">
                  <span
                    className={`status-pill status-${qaResult.verification_status.toLowerCase()}`}
                  >
                    {qaResult.verification_status === "PASS" ? (
                      <CheckCircle2 size={13} />
                    ) : (
                      <AlertTriangle size={13} />
                    )}
                    <span>{qaResult.verification_badge}</span>
                  </span>
                  <span className="mono text-xs text-secondary">
                    OCR Conf {(qaResult.confidence * 100).toFixed(1)}%
                  </span>
                </div>

                <p className="qa-answer-text">{qaResult.answer}</p>
                <p className="qa-verify-detail">{qaResult.verification_detail}</p>

                <div className="cited-row">
                  <span className="text-xs text-muted font-medium">Cited Bounding Boxes:</span>
                  <div className="pill-bar">
                    {qaResult.cited_region_ids.map((rid) => (
                      <button
                        key={rid}
                        type="button"
                        className="cited-chip mono"
                        onClick={() => onSelectRegion(rid)}
                      >
                        [{rid}] Highlight
                      </button>
                    ))}
                  </div>
                </div>

                <div className="citation-list">
                  {qaResult.citations.map((c) => (
                    <button
                      key={c.region_id}
                      type="button"
                      className={`citation-item ${
                        selectedRegion?.region_id === c.region_id ? "citation-item-active" : ""
                      }`}
                      onClick={() => onSelectRegion(c.region_id)}
                    >
                      <div className="citation-item-head">
                        <span className="mono font-semibold text-teal">
                          [{c.region_id}] {c.label}
                        </span>
                        <span className="mono text-xs text-secondary">
                          rel {(c.score * 100).toFixed(0)}%
                        </span>
                      </div>
                      <p className="citation-snippet">{c.snippet}</p>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </section>

          {/* Selected Region Inspector */}
          {selectedRegion && (
            <section className="panel inspector-panel" data-testid="region-inspector">
              <div className="panel-header">
                <div>
                  <h2 className="panel-title">
                    Spatial Region Inspector ·{" "}
                    <span className="mono text-indigo">{selectedRegion.region_id}</span>
                  </h2>
                  <p className="panel-subtitle">{selectedRegion.label}</p>
                </div>
                <span
                  className="badge mono"
                  style={{
                    borderColor: REGION_COLORS[selectedRegion.region_type].stroke,
                    color: REGION_COLORS[selectedRegion.region_type].stroke,
                    background: REGION_COLORS[selectedRegion.region_type].fill,
                  }}
                >
                  {selectedRegion.region_type}
                </span>
              </div>

              <div className="inspector-meta-grid">
                <div className="mini-metric">
                  <span className="mini-label">OCR Confidence</span>
                  <span className="mini-val mono text-teal">
                    {(selectedRegion.confidence * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="mini-metric">
                  <span className="mini-label">Normalized BBox</span>
                  <span className="mini-val mono text-xs">
                    [{selectedRegion.bbox.map((v) => v.toFixed(2)).join(", ")}]
                  </span>
                </div>
                <div className="mini-metric">
                  <span className="mini-label">Tokens</span>
                  <span className="mini-val mono">{selectedRegion.tokens}</span>
                </div>
                <div className="mini-metric">
                  <span className="mini-label">PII Status</span>
                  <span
                    className={`mini-val mono ${
                      selectedRegion.contains_pii
                        ? redactPii
                          ? "text-emerald"
                          : "text-amber"
                        : "text-secondary"
                    }`}
                  >
                    {selectedRegion.contains_pii
                      ? redactPii
                        ? "MASKED"
                        : `${selectedRegion.pii_entities.length} PII`
                      : "Clean"}
                  </span>
                </div>
              </div>

              {Object.keys(selectedRegion.key_values).length > 0 && (
                <div className="kv-list">
                  {Object.entries(selectedRegion.key_values).map(([k, v]) => (
                    <div key={k} className="kv-row">
                      <span className="kv-key">{k}</span>
                      <span className="kv-val mono">{v}</span>
                    </div>
                  ))}
                </div>
              )}

              <div className="raw-ocr-box">
                <div className="raw-ocr-label mono">EXTRACTED OCR TEXT</div>
                <pre className="raw-ocr-pre mono">{selectedRegion.text}</pre>
              </div>
            </section>
          )}
        </div>
      </div>
    </div>
  );
};
