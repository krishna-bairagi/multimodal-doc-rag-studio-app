import React, { useCallback, useEffect, useState } from "react";
import {
  Cpu,
  FileCode2,
  FileSearch,
  FileText,
  Layers,
  ScanLine,
  ShieldCheck,
  Stethoscope,
  Scale,
} from "lucide-react";
import {
  compareChunking,
  fetchDocuments,
  parseDocument,
  runDocumentQA,
} from "./api";
import { ChunkingLabTab } from "./components/ChunkingLabTab";
import { ExtractionAuditTab } from "./components/ExtractionAuditTab";
import { LayoutQaTab } from "./components/LayoutQaTab";
import type {
  ChunkCompareResponse,
  DocumentSummary,
  ParseResponse,
  QAResponse,
} from "./types";

type StudioTab = "layout_qa" | "extraction_audit" | "chunking_lab";

function getDocIcon(docId: string) {
  if (docId.startsWith("inv")) return <FileText size={16} />;
  if (docId.startsWith("lab")) return <Stethoscope size={16} />;
  if (docId.startsWith("msa")) return <Scale size={16} />;
  return <Cpu size={16} />;
}

export default function App() {
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [activeDocId, setActiveDocId] = useState<string>("inv-2026-8841");
  const [activeTab, setActiveTab] = useState<StudioTab>("layout_qa");

  const [ocrThreshold, setOcrThreshold] = useState<number>(0.8);
  const [redactPii, setRedactPii] = useState<boolean>(false);
  const [showTableCells, setShowTableCells] = useState<boolean>(true);
  const [selectedRegionId, setSelectedRegionId] = useState<string | null>(null);

  const [parseResult, setParseResult] = useState<ParseResponse | null>(null);
  const [qaResult, setQaResult] = useState<QAResponse | null>(null);
  const [qaLoading, setQaLoading] = useState<boolean>(false);

  const [windowChars, setWindowChars] = useState<number>(512);
  const [overlapChars, setOverlapChars] = useState<number>(64);
  const [chunkCompare, setChunkCompare] = useState<ChunkCompareResponse | null>(null);
  const [chunkLoading, setChunkLoading] = useState<boolean>(false);

  const [bootError, setBootError] = useState<string | null>(null);

  // Initial load of document corpus
  useEffect(() => {
    let mounted = true;
    fetchDocuments()
      .then((docs) => {
        if (!mounted) return;
        setDocuments(docs);
        if (docs.length > 0) {
          setActiveDocId(docs[0].doc_id);
        }
      })
      .catch((err) => {
        if (mounted) setBootError(String(err));
      });
    return () => {
      mounted = false;
    };
  }, []);

  // Re-parse whenever doc or OCR controls change
  useEffect(() => {
    if (!activeDocId) return;
    let mounted = true;
    parseDocument({
      doc_id: activeDocId,
      ocr_confidence_threshold: ocrThreshold,
      redact_pii: redactPii,
      show_table_cells: showTableCells,
    })
      .then((res) => {
        if (!mounted) return;
        setParseResult(res);
        setSelectedRegionId((prev) => {
          if (prev && res.regions.some((r) => r.region_id === prev)) return prev;
          return res.regions[0]?.region_id ?? null;
        });
      })
      .catch((err) => {
        if (mounted) setBootError(String(err));
      });
    return () => {
      mounted = false;
    };
  }, [activeDocId, ocrThreshold, redactPii, showTableCells]);

  // Run first sample QA automatically when switching documents (or re-run on PII toggle)
  const askQuestion = useCallback(
    async (question: string, docIdOverride?: string, piiOverride?: boolean) => {
      const targetDoc = docIdOverride ?? activeDocId;
      const targetPii = piiOverride ?? redactPii;
      setQaLoading(true);
      try {
        const res = await runDocumentQA({
          doc_id: targetDoc,
          question,
          redact_pii: targetPii,
          top_k: 3,
        });
        setQaResult(res);
        if (res.cited_region_ids.length > 0) {
          setSelectedRegionId(res.cited_region_ids[0]);
        }
      } catch (err) {
        setBootError(String(err));
      } finally {
        setQaLoading(false);
      }
    },
    [activeDocId, redactPii]
  );

  // Trigger initial sample QA whenever activeDocId changes and documents are loaded
  useEffect(() => {
    const doc = documents.find((d) => d.doc_id === activeDocId);
    if (!doc || doc.sample_questions.length === 0) return;
    void askQuestion(doc.sample_questions[0], doc.doc_id, redactPii);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeDocId, documents.length]);

  // Re-run current QA query if PII redaction toggles so answers stay synchronized
  useEffect(() => {
    if (!qaResult) return;
    void askQuestion(qaResult.question, activeDocId, redactPii);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [redactPii]);

  // Fetch chunking comparison when document or chunking params change
  useEffect(() => {
    if (!activeDocId) return;
    let mounted = true;
    setChunkLoading(true);
    compareChunking({
      doc_id: activeDocId,
      naive_window_chars: windowChars,
      naive_overlap_chars: overlapChars,
    })
      .then((res) => {
        if (mounted) setChunkCompare(res);
      })
      .catch((err) => {
        if (mounted) setBootError(String(err));
      })
      .finally(() => {
        if (mounted) setChunkLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, [activeDocId, windowChars, overlapChars]);

  const activeDocSummary = documents.find((d) => d.doc_id === activeDocId) ?? null;

  const handleJumpToRegion = (regionId: string) => {
    setSelectedRegionId(regionId);
    setActiveTab("layout_qa");
  };

  return (
    <div className="app-shell">
      {/* Topbar */}
      <header className="topbar">
        <div className="topbar-left">
          <div className="brand-mark" aria-hidden="true">
            <ScanLine size={22} className="text-teal" />
          </div>
          <div className="brand-copy">
            <div className="brand-title-row">
              <h1 className="brand-title">DocVision AI</h1>
              <span className="badge badge-teal mono">v1.0</span>
            </div>
            <p className="brand-subtitle">
              Multimodal Document OCR Layout Parser, Table Extractor &amp; Grounded Visual QA Studio
            </p>
          </div>
        </div>

        <div className="topbar-metrics">
          <div className="topbar-stat">
            <span className="topbar-stat-label">Corpus</span>
            <span className="topbar-stat-val mono text-indigo">{documents.length} Enterprise Docs</span>
          </div>
          <div className="topbar-stat">
            <span className="topbar-stat-label">Mean OCR Conf</span>
            <span className="topbar-stat-val mono text-teal">
              {parseResult ? `${(parseResult.mean_confidence * 100).toFixed(1)}%` : "—"}
            </span>
          </div>
          <div className="topbar-stat">
            <span className="topbar-stat-label">Audit Health</span>
            <span
              className={`topbar-stat-val mono ${
                parseResult && parseResult.audit_summary.fail > 0 ? "text-amber" : "text-emerald"
              }`}
            >
              {parseResult
                ? `${parseResult.audit_summary.pass} Pass · ${parseResult.audit_summary.fail} Flag`
                : "—"}
            </span>
          </div>
        </div>
      </header>

      {bootError && (
        <div className="error-banner" role="alert">
          <span>Connection notice: {bootError}</span>
        </div>
      )}

      {/* Enterprise Document Selector Ribbon */}
      <section className="doc-ribbon" aria-label="Enterprise Document Corpus">
        {documents.map((doc) => {
          const isActive = doc.doc_id === activeDocId;
          return (
            <button
              key={doc.doc_id}
              type="button"
              className={`doc-card ${isActive ? "doc-card-active" : ""}`}
              onClick={() => setActiveDocId(doc.doc_id)}
              data-testid={`doc-card-${doc.doc_id}`}
            >
              <div className="doc-card-top">
                <span className={`doc-icon ${isActive ? "doc-icon-active" : ""}`}>
                  {getDocIcon(doc.doc_id)}
                </span>
                <span className="mono text-xs text-muted">{doc.doc_number}</span>
                <span className="doc-conf-pill mono">
                  {(doc.mean_confidence * 100).toFixed(1)}%
                </span>
              </div>
              <div className="doc-card-title">{doc.short_title}</div>
              <div className="doc-card-cat">{doc.category}</div>
              <div className="doc-card-meta mono">
                <span>{doc.region_count} regions</span>
                <span>·</span>
                <span className="text-amber">{doc.warning_count} flag</span>
              </div>
            </button>
          );
        })}
      </section>

      {/* 3-Tab Studio Navigation */}
      <nav className="tab-nav" aria-label="Studio Workspace Tabs">
        <button
          type="button"
          className={`tab-btn ${activeTab === "layout_qa" ? "tab-btn-active" : ""}`}
          onClick={() => setActiveTab("layout_qa")}
          data-testid="tab-layout-qa"
        >
          <FileSearch size={15} />
          <span>1. OCR Layout &amp; Visual Citation QA</span>
        </button>

        <button
          type="button"
          className={`tab-btn ${activeTab === "extraction_audit" ? "tab-btn-active" : ""}`}
          onClick={() => setActiveTab("extraction_audit")}
          data-testid="tab-extraction-audit"
        >
          <FileCode2 size={15} />
          <span>2. Structured JSON &amp; Integrity Audit</span>
          {parseResult && parseResult.audit_summary.fail > 0 && (
            <span className="tab-count-pill mono">{parseResult.audit_summary.fail}</span>
          )}
        </button>

        <button
          type="button"
          className={`tab-btn ${activeTab === "chunking_lab" ? "tab-btn-active" : ""}`}
          onClick={() => setActiveTab("chunking_lab")}
          data-testid="tab-chunking-lab"
        >
          <Layers size={15} />
          <span>3. Layout-Aware vs Naive Chunking Lab</span>
        </button>
      </nav>

      {/* Active Workspace */}
      <main className="main-content">
        {!parseResult || !activeDocSummary ? (
          <section className="panel loading-panel">
            <ShieldCheck size={20} className="text-teal" />
            <span>Initializing Multimodal OCR Layout Engine...</span>
          </section>
        ) : (
          <>
            {activeTab === "layout_qa" && (
              <LayoutQaTab
                docSummary={activeDocSummary}
                parseResult={parseResult}
                qaResult={qaResult}
                qaLoading={qaLoading}
                ocrThreshold={ocrThreshold}
                redactPii={redactPii}
                showTableCells={showTableCells}
                selectedRegionId={selectedRegionId}
                onChangeThreshold={setOcrThreshold}
                onToggleRedactPii={() => setRedactPii((v) => !v)}
                onToggleTableCells={() => setShowTableCells((v) => !v)}
                onSelectRegion={setSelectedRegionId}
                onAskQuestion={(q) => void askQuestion(q)}
              />
            )}

            {activeTab === "extraction_audit" && (
              <ExtractionAuditTab
                parseResult={parseResult}
                onJumpToRegion={handleJumpToRegion}
              />
            )}

            {activeTab === "chunking_lab" && (
              <ChunkingLabTab
                chunkCompare={chunkCompare}
                windowChars={windowChars}
                overlapChars={overlapChars}
                loading={chunkLoading}
                onChangeWindow={setWindowChars}
                onChangeOverlap={setOverlapChars}
              />
            )}
          </>
        )}
      </main>
    </div>
  );
}
