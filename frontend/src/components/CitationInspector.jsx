import React, { useState } from "react";
import {
  Activity,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  Loader2,
  Maximize2,
  Minimize2,
  Search,
} from "lucide-react";
import { useCopilotStore } from "../store/useCopilotStore";
import TelemetryTab from "./TelemetryTab";

export default function CitationInspector() {
  const [pageSearch, setPageSearch] = useState("");
  const {
    rightTab,
    setRightTab,
    documentPage,
    activeCitation,
    isLoadingPage,
    openDocumentPage,
    focusedPane,
    toggleFocusPane,
  } = useCopilotStore();

  const renderHighlightedText = () => {
    if (!documentPage?.raw_text) {
      return (
        <p className="text-xs text-[#94A3B8]">
          Select a citation pill or load sample policies to inspect source text.
        </p>
      );
    }

    const text = documentPage.raw_text;
    const spans = [...(documentPage.highlighted_spans || [])].sort(
      (a, b) => a.character_start - b.character_start
    );

    // Also highlight user's within-page search query
    const queryLower = pageSearch.trim().toLowerCase();
    const searchSpans = [];
    if (queryLower.length >= 2) {
      let idx = text.toLowerCase().indexOf(queryLower);
      while (idx !== -1) {
        searchSpans.push({
          character_start: idx,
          character_end: idx + queryLower.length,
          kind: "search",
        });
        idx = text.toLowerCase().indexOf(queryLower, idx + queryLower.length);
      }
    }

    const combined = [
      ...spans.map((s) => ({
        start: Math.max(0, s.character_start),
        end: Math.min(text.length, s.character_end),
        kind: "citation",
      })),
      ...searchSpans.map((s) => ({
        start: s.character_start,
        end: s.character_end,
        kind: "search",
      })),
    ]
      .filter((s) => s.end > s.start)
      .sort((a, b) => a.start - b.start);

    if (combined.length === 0) {
      return (
        <div className="whitespace-pre-wrap font-sans text-xs leading-relaxed text-[#0F172A]">
          {text}
        </div>
      );
    }

    const merged = [];
    for (const sp of combined) {
      if (merged.length === 0 || sp.start >= merged[merged.length - 1].end) {
        merged.push({ ...sp });
      } else if (sp.kind === "search") {
        // Keep search highlight visible if inside citation
        merged[merged.length - 1].end = Math.max(
          merged[merged.length - 1].end,
          sp.end
        );
      } else {
        merged[merged.length - 1].end = Math.max(
          merged[merged.length - 1].end,
          sp.end
        );
      }
    }

    const segments = [];
    let cursor = 0;
    merged.forEach((m, idx) => {
      if (m.start > cursor) {
        segments.push(
          <span key={`plain_${idx}`}>{text.slice(cursor, m.start)}</span>
        );
      }
      segments.push(
        <mark
          key={`hl_${idx}`}
          className={
            m.kind === "search"
              ? "bg-amber-200 text-[#0F172A] rounded px-0.5 font-medium"
              : "bg-[#ECFDF5] text-[#0F172A] border-b-2 border-[#059669] rounded-sm px-0.5"
          }
        >
          {text.slice(m.start, m.end)}
        </mark>
      );
      cursor = m.end;
    });
    if (cursor < text.length) {
      segments.push(<span key="tail">{text.slice(cursor)}</span>);
    }

    return (
      <div className="whitespace-pre-wrap font-sans text-xs leading-relaxed text-[#0F172A]">
        {segments}
      </div>
    );
  };

  return (
    <section className="flex flex-col h-full bg-[#FFFFFF]">
      {/* Tab Switcher + Focus Toggle */}
      <div className="px-3 py-2.5 border-b border-[#E2E8F0] flex items-center gap-1.5">
        <div className="flex-1 flex items-center bg-[#F1F5F9] rounded-lg p-0.5 border border-[#E2E8F0]">
          <button
            onClick={() => setRightTab("document")}
            className={`flex-1 inline-flex items-center justify-center gap-1.5 rounded-md py-1.5 text-xs font-medium transition-all ${
              rightTab === "document"
                ? "bg-[#FFFFFF] text-[#059669] shadow-sm border border-[#E2E8F0]"
                : "text-[#475569] hover:text-[#0F172A]"
            }`}
          >
            <BookOpen className="w-3.5 h-3.5" />
            Source Page
          </button>
          <button
            onClick={() => setRightTab("telemetry")}
            className={`flex-1 inline-flex items-center justify-center gap-1.5 rounded-md py-1.5 text-xs font-medium transition-all ${
              rightTab === "telemetry"
                ? "bg-[#FFFFFF] text-[#4F46E5] shadow-sm border border-[#E2E8F0]"
                : "text-[#475569] hover:text-[#0F172A]"
            }`}
          >
            <Activity className="w-3.5 h-3.5" />
            Trace &amp; Telemetry
          </button>
        </div>

        <button
          onClick={() => toggleFocusPane("inspector")}
          className="p-1.5 rounded-lg hover:bg-[#F1F5F9] text-[#475569] transition-colors"
          title={
            focusedPane === "inspector"
              ? "Restore 3-column view"
              : "Expand Inspector pane"
          }
        >
          {focusedPane === "inspector" ? (
            <Minimize2 className="w-3.5 h-3.5" />
          ) : (
            <Maximize2 className="w-3.5 h-3.5" />
          )}
        </button>
      </div>

      {rightTab === "telemetry" ? (
        <TelemetryTab />
      ) : (
        <div className="flex-1 flex flex-col overflow-hidden">
          {/* Page Navigation + Search */}
          {documentPage && (
            <div className="px-4 py-3 border-b border-[#E2E8F0] bg-[#F8FAFC] space-y-2.5">
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-xs font-semibold text-[#0F172A] truncate">
                    {documentPage.policy_name}
                  </p>
                  {activeCitation && (
                    <p className="text-[11px] font-mono text-[#059669] truncate">
                      Cited: §{activeCitation.clause_id} ·{" "}
                      {activeCitation.section_title}
                    </p>
                  )}
                </div>

                <div className="flex items-center gap-1 shrink-0">
                  <button
                    disabled={documentPage.page_number <= 1 || isLoadingPage}
                    onClick={() =>
                      openDocumentPage(
                        documentPage.policy_id,
                        documentPage.page_number - 1
                      )
                    }
                    className="p-1 rounded-md bg-[#FFFFFF] border border-[#E2E8F0] text-[#475569] hover:text-[#0F172A] disabled:opacity-40"
                  >
                    <ChevronLeft className="w-3.5 h-3.5" />
                  </button>
                  <span className="text-[11px] font-mono text-[#0F172A] font-medium tabular-nums px-1.5">
                    Page {documentPage.page_number}/{documentPage.total_pages}
                  </span>
                  <button
                    disabled={
                      documentPage.page_number >= documentPage.total_pages ||
                      isLoadingPage
                    }
                    onClick={() =>
                      openDocumentPage(
                        documentPage.policy_id,
                        documentPage.page_number + 1
                      )
                    }
                    className="p-1 rounded-md bg-[#FFFFFF] border border-[#E2E8F0] text-[#475569] hover:text-[#0F172A] disabled:opacity-40"
                  >
                    <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>

              {/* Search within page */}
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-[#94A3B8] absolute left-2.5 top-2" />
                <input
                  type="text"
                  value={pageSearch}
                  onChange={(e) => setPageSearch(e.target.value)}
                  placeholder="Search within page..."
                  className="w-full rounded-lg bg-[#FFFFFF] border border-[#E2E8F0] focus:border-[#4F46E5] pl-8 pr-3 py-1.5 text-xs text-[#0F172A] placeholder:text-[#94A3B8] focus:outline-none"
                />
              </div>
            </div>
          )}

          {/* Document Page Content */}
          <div className="flex-1 overflow-y-auto p-4 bg-[#F8FAFC]/50">
            {isLoadingPage ? (
              <div className="flex items-center gap-2 text-xs text-[#475569]">
                <Loader2 className="w-4 h-4 animate-spin text-[#4F46E5]" />
                Loading source page...
              </div>
            ) : (
              <div className="rounded-2xl bg-[#FFFFFF] border border-[#E2E8F0] p-4 shadow-sm">
                {renderHighlightedText()}
              </div>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
