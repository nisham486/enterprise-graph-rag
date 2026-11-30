import React, { useState } from "react";
import {
  CheckCircle2,
  Copy,
  CornerDownLeft,
  FileText,
  Maximize2,
  MessageSquareText,
  Minimize2,
  Sparkles,
} from "lucide-react";
import { useCopilotStore } from "../store/useCopilotStore";
import HallucinationFallbackCard from "./HallucinationFallbackCard";

const PRESET_QUERIES = [
  {
    label: "Multi-Hop Breach & Force Majeure",
    query:
      "If a sub-processor breaches SLA Tier 1 during force majeure, what are the notice windows, liability caps, and exceptions?",
  },
  {
    label: "SLA Tier 1 Liquidated Damages",
    query:
      "What Liquidated Damages apply for SLA Tier 1 downtime under Clause 14.2.1?",
  },
  {
    label: "Sub-Processor Governance",
    query:
      "How does the Data Controller govern Sub-Processor audits and overrides?",
  },
  {
    label: "Out-of-Scope Fallback Test",
    query:
      "What is the quantum encryption cryptocurrency reimbursement rate for lunar satellites?",
  },
];

export default function CopilotStream() {
  const [input, setInput] = useState("");
  const {
    messages,
    isQuerying,
    submitQuery,
    inspectCitation,
    activeCitation,
    focusedPane,
    toggleFocusPane,
    showToast,
  } = useCopilotStore();

  const handleSend = async (e) => {
    e?.preventDefault();
    if (!input.trim() || isQuerying) return;
    const q = input;
    setInput("");
    await submitQuery(q);
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleCopy = (text) => {
    navigator.clipboard?.writeText(text);
    showToast("Copied response to clipboard.");
  };

  const renderInlineText = (lineText, citations = []) => {
    const parts = lineText.split(/(\[p\.\s*\d+\s*·\s*§[^\]]+\]|\*\*[^*]+\*\*|`[^`]+`)/g);
    return parts.map((part, idx) => {
      const citMatch = part.match(/^\[p\.\s*(\d+)\s*·\s*§([^\]]+)\]$/);
      if (citMatch) {
        const pageNum = parseInt(citMatch[1], 10);
        const clauseId = citMatch[2].trim();
        const targetCit =
          citations.find(
            (c) => c.page_number === pageNum && c.clause_id === clauseId
          ) || citations[0];
        const isActive =
          activeCitation?.citation_id === targetCit?.citation_id;

        return (
          <button
            key={idx}
            onClick={() => targetCit && inspectCitation(targetCit)}
            className={`inline-flex items-center mx-0.5 px-2 py-0.5 rounded-full font-mono text-[11px] font-medium tabular-nums transition-all ${
              isActive
                ? "bg-[#059669] text-white shadow-sm"
                : "bg-[#ECFDF5] hover:bg-emerald-100 text-[#059669] border border-emerald-200"
            }`}
            title="Click to jump to exact source page & highlight graph path"
          >
            {part}
          </button>
        );
      }

      if (part.startsWith("**") && part.endsWith("**")) {
        return (
          <strong key={idx} className="font-semibold text-[#0F172A]">
            {part.slice(2, -2)}
          </strong>
        );
      }

      if (part.startsWith("`") && part.endsWith("`")) {
        return (
          <code
            key={idx}
            className="rounded bg-[#F1F5F9] border border-[#E2E8F0] px-1.5 py-0.5 font-mono text-[11px] text-[#4F46E5]"
          >
            {part.slice(1, -1)}
          </code>
        );
      }

      return <span key={idx}>{part}</span>;
    });
  };

  const renderStructuredAnswer = (text, citations = []) => {
    const lines = text.split("\n");
    return (
      <div className="space-y-2 text-[13px] leading-relaxed text-[#475569]">
        {lines.map((line, i) => {
          const trimmed = line.trim();
          if (!trimmed) return null;
          if (trimmed.startsWith("### ")) {
            return (
              <h4 key={i} className="text-xs font-bold uppercase tracking-wider text-[#0F172A] pt-1">
                {trimmed.slice(4)}
              </h4>
            );
          }
          if (trimmed.startsWith("- ")) {
            return (
              <div key={i} className="flex items-start gap-2 pl-1">
                <span className="mt-2 h-1.5 w-1.5 rounded-full bg-[#4F46E5] shrink-0" />
                <div className="flex-1">{renderInlineText(trimmed.slice(2), citations)}</div>
              </div>
            );
          }
          return <p key={i}>{renderInlineText(trimmed, citations)}</p>;
        })}
      </div>
    );
  };

  return (
    <section className="flex flex-col h-full bg-[#FFFFFF] border-r border-[#E2E8F0]">
      {/* Column Header */}
      <div className="px-4 py-3 border-b border-[#E2E8F0] flex items-center justify-between">
        <div className="flex items-center gap-2">
          <MessageSquareText className="w-4 h-4 text-[#4F46E5]" />
          <h2 className="text-xs font-semibold uppercase tracking-wider text-[#0F172A]">
            Copilot &amp; Citation Stream
          </h2>
        </div>
        <button
          onClick={() => toggleFocusPane("copilot")}
          className="p-1 rounded-md hover:bg-[#F1F5F9] text-[#475569] transition-colors"
          title={focusedPane === "copilot" ? "Restore 3-column view" : "Expand Copilot pane"}
        >
          {focusedPane === "copilot" ? (
            <Minimize2 className="w-3.5 h-3.5" />
          ) : (
            <Maximize2 className="w-3.5 h-3.5" />
          )}
        </button>
      </div>

      {/* Stream */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-[#F8FAFC]/60">
        {messages.length === 0 ? (
          <div className="space-y-4">
            <div className="rounded-2xl bg-[#FFFFFF] border border-[#E2E8F0] p-4 shadow-sm">
              <div className="flex items-center gap-2 text-[#4F46E5] text-xs font-semibold mb-1.5">
                <Sparkles className="w-4 h-4" />
                <span>Verifiable Multi-Hop Policy Copilot</span>
              </div>
              <p className="text-xs text-[#475569] leading-relaxed">
                Ask cross-clause questions across your ingested agreements. Answers
                combine NetworkX graph traversal with dense vector retrieval and
                link every claim to an exact page span.
              </p>
            </div>

            <div>
              <p className="text-[11px] font-semibold uppercase tracking-wider text-[#94A3B8] mb-2">
                Try a Multi-Hop Prompt
              </p>
              <div className="space-y-2">
                {PRESET_QUERIES.map((item, idx) => (
                  <button
                    key={idx}
                    onClick={() => submitQuery(item.query)}
                    className="w-full text-left rounded-xl bg-[#FFFFFF] hover:bg-[#F1F5F9]/70 border border-[#E2E8F0] hover:border-indigo-300 p-3 transition-all shadow-sm"
                  >
                    <span className="block text-[11px] font-semibold text-[#4F46E5] mb-0.5">
                      {item.label}
                    </span>
                    <span className="block text-xs text-[#475569] leading-snug">
                      {item.query}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={`rounded-2xl p-4 border shadow-sm ${
                msg.role === "user"
                  ? "bg-indigo-50/70 border-indigo-200 ml-6"
                  : "bg-[#FFFFFF] border-[#E2E8F0] mr-2"
              }`}
            >
              <div className="flex items-center justify-between mb-2">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-[#94A3B8]">
                  {msg.role === "user" ? "Executive Query" : "Graph-RAG Copilot"}
                </span>

                <div className="flex items-center gap-2">
                  {msg.response && (
                    <span
                      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[11px] font-semibold tabular-nums ${
                        msg.response.fallback_triggered
                          ? "bg-[#FFFBEB] border-amber-200 text-[#B45309]"
                          : "bg-[#ECFDF5] border-emerald-200 text-[#059669]"
                      }`}
                    >
                      {!msg.response.fallback_triggered && (
                        <CheckCircle2 className="w-3 h-3" />
                      )}
                      {Math.round(msg.response.grounding_score * 100)}% Grounded
                    </span>
                  )}
                  {msg.role === "assistant" && (
                    <button
                      onClick={() => handleCopy(msg.content)}
                      className="p-1 rounded hover:bg-[#F1F5F9] text-[#94A3B8] hover:text-[#0F172A] transition-colors"
                      title="Copy answer"
                    >
                      <Copy className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              </div>

              {msg.role === "assistant" && msg.response
                ? renderStructuredAnswer(msg.content, msg.response.citations)
                : <p className="text-[13px] font-medium text-[#0F172A] leading-relaxed">{msg.content}</p>}

              {msg.response?.fallback_triggered && (
                <HallucinationFallbackCard
                  detail={msg.response.fallback_detail}
                  onSuggestClick={(suggested) => submitQuery(suggested)}
                />
              )}

              {msg.response?.citations?.length > 0 && (
                <div className="mt-3 pt-3 border-t border-[#E2E8F0]">
                  <p className="text-[11px] font-medium text-[#94A3B8] mb-2">
                    Verified Source Citations ({msg.response.citations.length})
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {msg.response.citations.map((cit) => {
                      const isActive =
                        activeCitation?.citation_id === cit.citation_id;
                      return (
                        <button
                          key={cit.citation_id}
                          onClick={() => inspectCitation(cit)}
                          className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-[11px] font-mono transition-all tabular-nums ${
                            isActive
                              ? "bg-[#059669] text-white shadow-sm"
                              : "bg-[#ECFDF5] hover:bg-emerald-100 text-[#059669] border border-emerald-200"
                          }`}
                        >
                          <FileText className="w-3 h-3" />
                          <span>
                            p.{cit.page_number} · §{cit.clause_id}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>
          ))
        )}

        {/* Skeleton Loading State */}
        {isQuerying && (
          <div className="rounded-2xl bg-[#FFFFFF] border border-[#E2E8F0] p-4 space-y-2.5 animate-pulse">
            <div className="h-3 w-28 bg-[#E2E8F0] rounded" />
            <div className="h-3 w-full bg-[#F1F5F9] rounded" />
            <div className="h-3 w-5/6 bg-[#F1F5F9] rounded" />
          </div>
        )}
      </div>

      {/* Composer */}
      <form
        onSubmit={handleSend}
        className="p-3.5 border-t border-[#E2E8F0] bg-[#FFFFFF]"
      >
        <div className="relative rounded-xl bg-[#F8FAFC] border border-[#CBD5E1] focus-within:border-[#4F46E5] focus-within:bg-[#FFFFFF] transition-all">
          <textarea
            rows={2}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a multi-hop policy question (Enter to submit)..."
            className="w-full resize-none bg-transparent px-3.5 py-2.5 pr-11 text-xs text-[#0F172A] placeholder:text-[#94A3B8] focus:outline-none"
          />
          <button
            type="submit"
            disabled={!input.trim() || isQuerying}
            className="absolute right-2 bottom-2 p-2 rounded-lg bg-[#4F46E5] hover:bg-indigo-700 text-white disabled:opacity-40 transition-colors"
            title="Submit Query"
          >
            <CornerDownLeft className="w-3.5 h-3.5" />
          </button>
        </div>
      </form>
    </section>
  );
}
