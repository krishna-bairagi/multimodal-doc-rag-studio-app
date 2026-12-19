import React from "react";
import { AlertTriangle, CheckCircle2, Columns3, Scissors, SlidersHorizontal } from "lucide-react";
import type { ChunkCompareResponse } from "../types";

interface ChunkingLabTabProps {
  chunkCompare: ChunkCompareResponse | null;
  windowChars: number;
  overlapChars: number;
  loading: boolean;
  onChangeWindow: (chars: number) => void;
  onChangeOverlap: (chars: number) => void;
}

export const ChunkingLabTab: React.FC<ChunkingLabTabProps> = ({
  chunkCompare,
  windowChars,
  overlapChars,
  loading,
  onChangeWindow,
  onChangeOverlap,
}) => {
  if (!chunkCompare) {
    return (
      <section className="panel">
        <p className="text-secondary">Loading Layout-Aware vs Naive Chunking comparison...</p>
      </section>
    );
  }

  const { layout_metrics: lm, naive_metrics: nm, delta_summary: delta } = chunkCompare;

  return (
    <div className="tab-stack">
      {/* Controls */}
      <section className="panel controls-panel">
        <div className="controls-row">
          <div className="slider-group">
            <label htmlFor="naive-window" className="control-label">
              <SlidersHorizontal size={14} className="inline-icon text-amber" />
              Naive Fixed-Window Size:{" "}
              <span className="mono text-amber font-semibold">{windowChars} chars</span>
            </label>
            <input
              id="naive-window"
              type="range"
              min={280}
              max={760}
              step={16}
              value={windowChars}
              onChange={(e) => onChangeWindow(parseInt(e.target.value, 10))}
              className="range-slider"
            />
          </div>

          <div className="slider-group">
            <label htmlFor="naive-overlap" className="control-label">
              <Scissors size={14} className="inline-icon text-indigo" />
              Naive Overlap:{" "}
              <span className="mono text-indigo font-semibold">{overlapChars} chars</span>
            </label>
            <input
              id="naive-overlap"
              type="range"
              min={0}
              max={160}
              step={16}
              value={overlapChars}
              onChange={(e) => onChangeOverlap(parseInt(e.target.value, 10))}
              className="range-slider"
            />
          </div>

          <div className="badge badge-teal mono">
            {loading ? "Recomputing..." : `Recall@3 Gain +${delta.recall_at_3_gain_pts.toFixed(1)} pts`}
          </div>
        </div>
      </section>

      {/* Comparative KPI Cards */}
      <section className="kpi-grid">
        <div className="kpi-card">
          <span className="kpi-label">Table Integrity</span>
          <div className="kpi-compare">
            <span className="kpi-value mono text-teal">{lm.table_integrity_pct.toFixed(0)}%</span>
            <span className="mono text-xs text-rose">vs {nm.table_integrity_pct.toFixed(0)}% naive</span>
          </div>
          <span className="kpi-hint">
            +{delta.table_integrity_gain_pts.toFixed(1)} pts atomic table preservation
          </span>
        </div>

        <div className="kpi-card">
          <span className="kpi-label">Header Preservation</span>
          <div className="kpi-compare">
            <span className="kpi-value mono text-emerald">
              {lm.header_preservation_pct.toFixed(0)}%
            </span>
            <span className="mono text-xs text-amber">
              vs {nm.header_preservation_pct.toFixed(0)}% naive
            </span>
          </div>
          <span className="kpi-hint">Every block inherits document header metadata</span>
        </div>

        <div className="kpi-card">
          <span className="kpi-label">Cross-Column Corruption</span>
          <div className="kpi-compare">
            <span className="kpi-value mono text-teal">
              {lm.cross_column_corruption_pct.toFixed(0)}%
            </span>
            <span className="mono text-xs text-rose">
              vs {nm.cross_column_corruption_pct.toFixed(0)}% naive
            </span>
          </div>
          <span className="kpi-hint">2D bounding boxes prevent left/right text bleed</span>
        </div>

        <div className="kpi-card">
          <span className="kpi-label">Visual QA Recall@3</span>
          <div className="kpi-compare">
            <span className="kpi-value mono text-indigo">{lm.qa_recall_at_3.toFixed(1)}%</span>
            <span className="mono text-xs text-amber">vs {nm.qa_recall_at_3.toFixed(1)}% naive</span>
          </div>
          <span className="kpi-hint">
            Layout chunks ({lm.chunk_count}) · avg {lm.avg_tokens} tok
          </span>
        </div>
      </section>

      {/* Side-by-Side Chunk Comparison */}
      <div className="chunk-split">
        {/* Layout-Aware Chunks */}
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">
                <CheckCircle2 size={16} className="inline-icon text-teal" />
                Layout-Aware Semantic Block Chunking
              </h2>
              <p className="panel-subtitle">
                {lm.chunk_count} atomic chunks aligned to 2D OCR bounding boxes · 100% table integrity
              </p>
            </div>
            <span className="badge badge-teal mono">{lm.avg_tokens} avg tok</span>
          </div>

          <div className="chunk-list">
            {chunkCompare.layout_chunks.map((c) => (
              <article key={c.chunk_id} className="chunk-card chunk-card-good">
                <div className="chunk-card-head">
                  <div className="pill-bar">
                    <span className="mono font-semibold text-teal">{c.chunk_id}</span>
                    {c.source_regions.map((r) => (
                      <span key={r} className="mini-tag mono">
                        {r}
                      </span>
                    ))}
                    {c.region_types.map((rt) => (
                      <span key={rt} className="mini-tag mini-tag-indigo mono">
                        {rt}
                      </span>
                    ))}
                  </div>
                  <span className="mono text-xs text-muted nowrap">
                    {c.char_count} ch · ~{c.token_estimate} tok
                  </span>
                </div>
                <pre className="chunk-pre mono">{c.text}</pre>
                <p className="chunk-note text-teal">{c.note}</p>
              </article>
            ))}
          </div>
        </section>

        {/* Naive Fixed-Window Chunks */}
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">
                <Columns3 size={16} className="inline-icon text-amber" />
                Naive {windowChars}-Char Fixed-Window Chunking
              </h2>
              <p className="panel-subtitle">
                {nm.chunk_count} blind sliding-window slices · tears tables &amp; interleaves columns
              </p>
            </div>
            <span className="badge badge-amber mono">{nm.avg_tokens} avg tok</span>
          </div>

          <div className="chunk-list">
            {chunkCompare.naive_chunks.map((c) => {
              const hasDefect = !c.preserves_table || c.cross_column_corrupted;
              return (
                <article
                  key={c.chunk_id}
                  className={`chunk-card ${hasDefect ? "chunk-card-warn" : "chunk-card-neutral"}`}
                >
                  <div className="chunk-card-head">
                    <div className="pill-bar">
                      <span className="mono font-semibold text-amber">{c.chunk_id}</span>
                      {!c.preserves_table && (
                        <span className="defect-pill mono">
                          <AlertTriangle size={11} /> TABLE SPLIT
                        </span>
                      )}
                      {c.cross_column_corrupted && (
                        <span className="defect-pill mono">
                          <AlertTriangle size={11} /> COL BLEED
                        </span>
                      )}
                    </div>
                    <span className="mono text-xs text-muted nowrap">
                      {c.char_count} ch · ~{c.token_estimate} tok
                    </span>
                  </div>
                  <pre className="chunk-pre mono">{c.text}</pre>
                  <p className={`chunk-note ${hasDefect ? "text-amber" : "text-secondary"}`}>
                    {c.note}
                  </p>
                </article>
              );
            })}
          </div>
        </section>
      </div>
    </div>
  );
};
