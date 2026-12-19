import React from "react";
import type { LayoutRegion, RegionType } from "../types";

interface DocumentCanvasProps {
  docNumber: string;
  title: string;
  pageWidth: number;
  pageHeight: number;
  allRegions: LayoutRegion[];
  visibleRegions: LayoutRegion[];
  enabledTypes: Record<RegionType, boolean>;
  showBoundingBoxes: boolean;
  showTableCells: boolean;
  redactPii: boolean;
  selectedRegionId: string | null;
  citedRegionIds: string[];
  onSelectRegion: (regionId: string) => void;
}

export const REGION_COLORS: Record<
  RegionType,
  { stroke: string; fill: string; badgeBg: string; label: string }
> = {
  HEADER: {
    stroke: "#6366f1",
    fill: "rgba(99, 102, 241, 0.10)",
    badgeBg: "#4f46e5",
    label: "HEADER",
  },
  KEY_VALUE: {
    stroke: "#0ea5e9",
    fill: "rgba(14, 165, 233, 0.09)",
    badgeBg: "#0284c7",
    label: "KEY_VALUE",
  },
  TABLE: {
    stroke: "#14b8a6",
    fill: "rgba(20, 184, 166, 0.09)",
    badgeBg: "#0d9488",
    label: "TABLE",
  },
  CLAUSE: {
    stroke: "#8b5cf6",
    fill: "rgba(139, 92, 246, 0.09)",
    badgeBg: "#7c3aed",
    label: "CLAUSE",
  },
  WARNING: {
    stroke: "#f59e0b",
    fill: "rgba(245, 158, 11, 0.14)",
    badgeBg: "#d97706",
    label: "WARNING",
  },
  SIGNATURE: {
    stroke: "#10b981",
    fill: "rgba(16, 185, 129, 0.10)",
    badgeBg: "#059669",
    label: "SIGNATURE",
  },
};

function wrapLines(text: string, maxChars: number, maxLines: number): string[] {
  const rawLines = text.split("\n");
  const out: string[] = [];
  for (const raw of rawLines) {
    const words = raw.trim().split(/\s+/);
    let current = "";
    for (const w of words) {
      if (!w) continue;
      const candidate = current ? `${current} ${w}` : w;
      if (candidate.length <= maxChars) {
        current = candidate;
      } else {
        if (current) out.push(current);
        current = w.length > maxChars ? `${w.slice(0, maxChars - 1)}…` : w;
        if (out.length >= maxLines) break;
      }
    }
    if (current && out.length < maxLines) out.push(current);
    if (out.length >= maxLines) break;
  }
  return out.slice(0, maxLines);
}

function truncate(text: string, maxChars: number): string {
  if (text.length <= maxChars) return text;
  return `${text.slice(0, Math.max(1, maxChars - 1))}…`;
}

export const DocumentCanvas: React.FC<DocumentCanvasProps> = ({
  docNumber,
  pageWidth,
  pageHeight,
  allRegions,
  visibleRegions,
  enabledTypes,
  showBoundingBoxes,
  showTableCells,
  redactPii,
  selectedRegionId,
  citedRegionIds,
  onSelectRegion,
}) => {
  const visibleMap = new Map(visibleRegions.map((r) => [r.region_id, r]));
  const citedSet = new Set(citedRegionIds);

  return (
    <div className="canvas-frame">
      <svg
        viewBox={`0 0 ${pageWidth} ${pageHeight}`}
        className="doc-svg"
        role="img"
        aria-label={`Interactive OCR Layout Canvas for ${docNumber}`}
      >
        <defs>
          <filter id="citeGlow" x="-15%" y="-15%" width="130%" height="130%">
            <feGaussianBlur stdDeviation="4" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
          <linearGradient id="paperBg" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#ffffff" />
            <stop offset="100%" stopColor="#f3f6fb" />
          </linearGradient>
        </defs>

        {/* Crisp document paper sheet */}
        <rect
          x={0}
          y={0}
          width={pageWidth}
          height={pageHeight}
          rx={10}
          fill="url(#paperBg)"
        />
        <rect
          x={1}
          y={1}
          width={pageWidth - 2}
          height={pageHeight - 2}
          rx={10}
          fill="none"
          stroke="#cbd5e1"
          strokeWidth={1.2}
        />

        {/* Subtle document top accent bar */}
        <rect x={0} y={0} width={pageWidth} height={6} rx={3} fill="#1e293b" />

        {/* Layer 1: Authentic underlying document content */}
        {allRegions.map((baseRegion) => {
          // Use visible version (which has PII redacted text if active) or fallback to base
          const reg = visibleMap.get(baseRegion.region_id) ?? baseRegion;
          const [nx1, ny1, nx2, ny2] = reg.bbox;
          const x = nx1 * pageWidth;
          const y = ny1 * pageHeight;
          const w = (nx2 - nx1) * pageWidth;
          const h = (ny2 - ny1) * pageHeight;
          const isHeader = reg.region_type === "HEADER";
          const isTable = reg.region_type === "TABLE";
          const isWarning = reg.region_type === "WARNING";
          const isSig = reg.region_type === "SIGNATURE";

          const maxChars = Math.max(24, Math.floor((w - 20) / 5.4));
          const maxLines = Math.max(2, Math.floor((h - 22) / 13.5));
          const displayLines = wrapLines(reg.text, maxChars, maxLines);

          return (
            <g key={`paper-${reg.region_id}`} pointerEvents="none">
              {/* Paper region background tint */}
              <rect
                x={x}
                y={y}
                width={w}
                height={h}
                rx={4}
                fill={
                  isHeader
                    ? "#0f172a"
                    : isWarning
                      ? "#fffbeb"
                      : isSig
                        ? "#f8fafc"
                        : "#ffffff"
                }
                stroke={
                  isWarning
                    ? "#f59e0b"
                    : isHeader
                      ? "#1e293b"
                      : "#e2e8f0"
                }
                strokeWidth={0.9}
              />

              {isHeader && (
                <>
                  <text
                    x={x + 12}
                    y={y + 24}
                    fill="#f8fafc"
                    fontSize={11}
                    fontWeight={700}
                    fontFamily="Inter, sans-serif"
                  >
                    {truncate(reg.text.split("\n")[0] || reg.label, 68)}
                  </text>
                  <text
                    x={x + 12}
                    y={y + 44}
                    fill="#94a3b8"
                    fontSize={9}
                    fontFamily="JetBrains Mono, monospace"
                  >
                    {truncate(reg.text.split("\n")[1] || docNumber, 78)}
                  </text>
                  <line
                    x1={x + 12}
                    y1={y + 56}
                    x2={x + w - 12}
                    y2={y + 56}
                    stroke="#334155"
                    strokeWidth={0.8}
                  />
                  <text
                    x={x + 12}
                    y={y + 70}
                    fill="#38bdf8"
                    fontSize={8.2}
                    fontWeight={600}
                    fontFamily="JetBrains Mono, monospace"
                  >
                    {`DOC_ID: ${docNumber}  ·  PAGE 1/1  ·  600×760 NORMALIZED OCR SPACE`}
                  </text>
                </>
              )}

              {isTable && reg.table_headers.length > 0 && (
                <>
                  <text
                    x={x + 10}
                    y={y + 13}
                    fill="#0f172a"
                    fontSize={8.6}
                    fontWeight={700}
                    fontFamily="Inter, sans-serif"
                  >
                    {reg.label.toUpperCase()}
                  </text>
                  {(() => {
                    const padX = 7;
                    const topY = y + 17;
                    const botY = y + h - 8;
                    const totalRows = 1 + reg.table_rows.length;
                    const rowH = (botY - topY) / totalRows;
                    const cols = reg.table_headers.length;

                    // Align underlying paper columns precisely with OCR table_cells x-coordinates when available
                    const headerCells = baseRegion.table_cells
                      .filter((c) => c.is_header)
                      .sort((a, b) => a.col_index - b.col_index);
                    const colRects =
                      headerCells.length === cols
                        ? headerCells.map((c) => ({
                            cx: c.bbox[0] * pageWidth,
                            cw: (c.bbox[2] - c.bbox[0]) * pageWidth,
                          }))
                        : Array.from({ length: cols }, (_, idx) => {
                            const uniformW = (w - padX * 2) / cols;
                            return { cx: x + padX + idx * uniformW, cw: uniformW };
                          });

                    return (
                      <g>
                        {/* Header strip */}
                        <rect
                          x={x + padX}
                          y={topY}
                          width={w - padX * 2}
                          height={rowH}
                          fill="#e2e8f0"
                        />
                        {reg.table_headers.map((hdr, cIdx) => {
                          const { cx, cw } = colRects[cIdx];
                          return (
                            <text
                              key={`th-${cIdx}`}
                              x={cx + 5}
                              y={topY + rowH * 0.66}
                              fill="#0f172a"
                              fontSize={8}
                              fontWeight={700}
                              fontFamily="Inter, sans-serif"
                            >
                              {truncate(hdr, Math.max(5, Math.floor((cw - 8) / 5.2)))}
                            </text>
                          );
                        })}
                        {reg.table_rows.map((row, rIdx) => {
                          const ry = topY + (rIdx + 1) * rowH;
                          const isFlagRow =
                            row[row.length - 1]?.includes("HIGH") ||
                            row[row.length - 1]?.includes("CRITICAL") ||
                            row[0] === "8544.42" ||
                            row[0]?.includes("g6e.12xlarge");
                          return (
                            <g key={`tr-${rIdx}`}>
                              <rect
                                x={x + padX}
                                y={ry}
                                width={w - padX * 2}
                                height={rowH}
                                fill={
                                  isFlagRow
                                    ? "#fef3c7"
                                    : rIdx % 2 === 1
                                      ? "#f8fafc"
                                      : "#ffffff"
                                }
                              />
                              <line
                                x1={x + padX}
                                y1={ry}
                                x2={x + w - padX}
                                y2={ry}
                                stroke="#cbd5e1"
                                strokeWidth={0.6}
                              />
                              {row.map((val, cIdx) => {
                                const { cx, cw } = colRects[cIdx];
                                return (
                                  <text
                                    key={`td-${rIdx}-${cIdx}`}
                                    x={cx + 5}
                                    y={ry + rowH * 0.66}
                                    fill={
                                      isFlagRow && cIdx === row.length - 1
                                        ? "#b45309"
                                        : "#1e293b"
                                    }
                                    fontSize={7.8}
                                    fontWeight={
                                      isFlagRow && cIdx === row.length - 1 ? 700 : 500
                                    }
                                    fontFamily={
                                      cIdx >= cols - 2
                                        ? "JetBrains Mono, monospace"
                                        : "Inter, sans-serif"
                                    }
                                  >
                                    {truncate(val, Math.max(5, Math.floor((cw - 8) / 5.0)))}
                                  </text>
                                );
                              })}
                            </g>
                          );
                        })}
                      </g>
                    );
                  })()}
                </>
              )}

              {!isHeader && !isTable && (
                <>
                  <text
                    x={x + 10}
                    y={y + 15}
                    fill={isWarning ? "#92400e" : "#0f172a"}
                    fontSize={8.4}
                    fontWeight={700}
                    fontFamily="Inter, sans-serif"
                  >
                    {truncate(reg.label.toUpperCase(), Math.floor((w - 18) / 5.5))}
                  </text>
                  {displayLines.map((line, lIdx) => {
                    const hasRedacted = line.includes("[REDACTED");
                    const ly = y + 30 + lIdx * 13;
                    if (ly > y + h - 6) return null;
                    return (
                      <g key={`ln-${lIdx}`}>
                        {redactPii && hasRedacted && (
                          <rect
                            x={x + 8}
                            y={ly - 9}
                            width={Math.min(w - 16, line.length * 5.05 + 6)}
                            height={11.5}
                            rx={2}
                            fill="#0f172a"
                          />
                        )}
                        <text
                          x={x + 10}
                          y={ly}
                          fill={
                            redactPii && hasRedacted
                              ? "#fbbf24"
                              : isWarning
                                ? "#78350f"
                                : "#334155"
                          }
                          fontSize={8.1}
                          fontFamily={
                            redactPii && hasRedacted
                              ? "JetBrains Mono, monospace"
                              : "Inter, sans-serif"
                          }
                        >
                          {line}
                        </text>
                      </g>
                    );
                  })}
                </>
              )}
            </g>
          );
        })}

        {/* Layer 2: Interactive OCR Layout Bounding Boxes, Table Sub-Cells & Glowing Citations */}
        {visibleRegions
          .filter((r) => enabledTypes[r.region_type])
          .map((reg) => {
            const [nx1, ny1, nx2, ny2] = reg.bbox;
            const x = nx1 * pageWidth;
            const y = ny1 * pageHeight;
            const w = (nx2 - nx1) * pageWidth;
            const h = (ny2 - ny1) * pageHeight;
            const palette = REGION_COLORS[reg.region_type];
            const isSelected = selectedRegionId === reg.region_id;
            const isCited = citedSet.has(reg.region_id);

            return (
              <g
                key={`box-${reg.region_id}`}
                className="svg-region-hit"
                onClick={() => onSelectRegion(reg.region_id)}
                role="button"
                tabIndex={0}
                aria-label={`Inspect region ${reg.region_id} ${reg.label}`}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    onSelectRegion(reg.region_id);
                  }
                }}
              >
                {/* Optional Table Cell Sub-Boxes */}
                {showBoundingBoxes &&
                  showTableCells &&
                  reg.table_cells.map((cell) => {
                    const [cx1, cy1, cx2, cy2] = cell.bbox;
                    return (
                      <rect
                        key={cell.cell_id}
                        x={cx1 * pageWidth}
                        y={cy1 * pageHeight}
                        width={(cx2 - cx1) * pageWidth}
                        height={(cy2 - cy1) * pageHeight}
                        fill={
                          cell.flagged
                            ? "rgba(245, 158, 11, 0.24)"
                            : "rgba(20, 184, 166, 0.04)"
                        }
                        stroke={cell.flagged ? "#f59e0b" : "rgba(20, 184, 166, 0.45)"}
                        strokeWidth={cell.flagged ? 1.4 : 0.65}
                        strokeDasharray={cell.is_header ? undefined : "2 2"}
                      />
                    );
                  })}

                {/* Glowing Citation Halo when referenced by Spatial Visual QA */}
                {isCited && (
                  <rect
                    x={x - 3}
                    y={y - 3}
                    width={w + 6}
                    height={h + 6}
                    rx={6}
                    fill="rgba(45, 212, 191, 0.14)"
                    stroke="#2dd4bf"
                    strokeWidth={3}
                    filter="url(#citeGlow)"
                    className="cited-pulse"
                    data-cited-region={reg.region_id}
                  />
                )}

                {/* Primary Region Bounding Box */}
                {(showBoundingBoxes || isSelected || isCited) && (
                  <rect
                    x={x}
                    y={y}
                    width={w}
                    height={h}
                    rx={4}
                    fill={
                      isSelected
                        ? "rgba(99, 102, 241, 0.18)"
                        : isCited
                          ? "rgba(20, 184, 166, 0.14)"
                          : palette.fill
                    }
                    stroke={isCited ? "#14b8a6" : palette.stroke}
                    strokeWidth={isSelected || isCited ? 2.4 : 1.5}
                  />
                )}

                {/* Top-Left Region Tag Pill */}
                {(showBoundingBoxes || isSelected || isCited) && (
                  <g>
                    <rect
                      x={x}
                      y={Math.max(2, y - 14)}
                      width={isCited ? 124 : 96}
                      height={14}
                      rx={3}
                      fill={isCited ? "#0f766e" : palette.badgeBg}
                    />
                    <text
                      x={x + 5}
                      y={Math.max(12, y - 4)}
                      fill="#ffffff"
                      fontSize={8}
                      fontWeight={700}
                      fontFamily="JetBrains Mono, monospace"
                    >
                      {isCited
                        ? `${reg.region_id} · CITED ★`
                        : `${reg.region_id} · ${(reg.confidence * 100).toFixed(1)}%`}
                    </text>
                  </g>
                )}

                {/* PII Masked Indicator Stamp */}
                {redactPii && reg.contains_pii && (
                  <g>
                    <rect
                      x={x + w - 76}
                      y={Math.max(2, y - 14)}
                      width={76}
                      height={14}
                      rx={3}
                      fill="#b45309"
                    />
                    <text
                      x={x + w - 71}
                      y={Math.max(12, y - 4)}
                      fill="#fef3c7"
                      fontSize={7.8}
                      fontWeight={700}
                      fontFamily="JetBrains Mono, monospace"
                    >
                      PII MASKED
                    </text>
                  </g>
                )}
              </g>
            );
          })}
      </svg>
    </div>
  );
};
