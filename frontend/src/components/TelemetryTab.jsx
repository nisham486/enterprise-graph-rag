import React from "react";
import { Clock, Cpu, GitCommitHorizontal, ShieldCheck } from "lucide-react";
import { useCopilotStore } from "../store/useCopilotStore";

export default function TelemetryTab() {
  const { latestResponse } = useCopilotStore();

  if (!latestResponse) {
    return (
      <div className="p-5 text-xs text-[#94A3B8]">
        Submit a query to inspect the Grounding Score meter, RRF vector vs. graph
        proximity scores, BFS/DFS path trace, and query latency.
      </div>
    );
  }

  const groundingPct = Math.round((latestResponse.grounding_score || 0) * 100);
  const isVerified = !latestResponse.fallback_triggered;
  const latency = latestResponse.latency || {};

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-4 text-xs bg-[#F8FAFC]/50">
      {/* Grounding Score Meter */}
      <div className="rounded-2xl bg-[#FFFFFF] border border-[#E2E8F0] p-4 shadow-sm">
        <div className="flex items-center justify-between mb-2">
          <span className="flex items-center gap-1.5 font-semibold text-[#0F172A]">
            <ShieldCheck
              className={`w-4 h-4 ${isVerified ? "text-[#059669]" : "text-[#B45309]"}`}
            />
            Semantic Grounding Score
          </span>
          <span
            className={`font-mono font-bold tabular-nums ${
              isVerified ? "text-[#059669]" : "text-[#B45309]"
            }`}
          >
            {groundingPct}%
          </span>
        </div>
        <div className="h-2.5 w-full rounded-full bg-[#F1F5F9] overflow-hidden">
          <div
            className={`h-full rounded-full transition-all ${
              isVerified ? "bg-[#059669]" : "bg-[#B45309]"
            }`}
            style={{ width: `${groundingPct}%` }}
          />
        </div>
        <div className="mt-2.5 flex items-center justify-between text-[11px] text-[#475569] font-mono tabular-nums">
          <span>Traversal: {latestResponse.traversal_algo}</span>
          <span>
            Hops: {latestResponse.graph_path?.length || 0} / {latestResponse.max_hops}
          </span>
        </div>
      </div>

      {/* Latency Breakdown */}
      <div className="rounded-2xl bg-[#FFFFFF] border border-[#E2E8F0] p-4 shadow-sm">
        <div className="flex items-center justify-between mb-3">
          <span className="flex items-center gap-1.5 font-semibold text-[#0F172A]">
            <Clock className="w-3.5 h-3.5 text-[#4F46E5]" />
            Query Latency
          </span>
          <span className="font-mono font-semibold text-[#4F46E5] tabular-nums">
            {latency.total_ms} ms
          </span>
        </div>
        <div className="grid grid-cols-2 gap-2 font-mono text-[11px] tabular-nums">
          <div className="rounded-xl bg-[#F8FAFC] p-2.5 border border-[#E2E8F0]">
            <p className="text-[#94A3B8]">Vector Search</p>
            <p className="text-[#0F172A] font-semibold mt-0.5">{latency.vector_ms} ms</p>
          </div>
          <div className="rounded-xl bg-[#F8FAFC] p-2.5 border border-[#E2E8F0]">
            <p className="text-[#94A3B8]">Graph Traversal</p>
            <p className="text-[#0F172A] font-semibold mt-0.5">{latency.graph_ms} ms</p>
          </div>
          <div className="rounded-xl bg-[#F8FAFC] p-2.5 border border-[#E2E8F0]">
            <p className="text-[#94A3B8]">RRF Rerank</p>
            <p className="text-[#0F172A] font-semibold mt-0.5">{latency.rerank_ms} ms</p>
          </div>
          <div className="rounded-xl bg-[#F8FAFC] p-2.5 border border-[#E2E8F0]">
            <p className="text-[#94A3B8]">Guardrails</p>
            <p className="text-[#0F172A] font-semibold mt-0.5">{latency.guardrail_ms} ms</p>
          </div>
        </div>
      </div>

      {/* BFS/DFS Path Trace */}
      {latestResponse.graph_path?.length > 0 && (
        <div className="rounded-2xl bg-[#FFFFFF] border border-[#E2E8F0] p-4 shadow-sm">
          <p className="flex items-center gap-1.5 font-semibold text-[#0F172A] mb-2.5">
            <GitCommitHorizontal className="w-3.5 h-3.5 text-[#0D9488]" />
            BFS / DFS Path Trace
          </p>
          <div className="space-y-1.5 font-mono text-[11px]">
            {latestResponse.graph_path.map((step, i) => (
              <div
                key={i}
                className="rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] px-2.5 py-1.5 text-[#0F172A]"
              >
                <span className="text-[#4F46E5] font-medium">{step.from_node}</span>{" "}
                <span className="text-[#059669]">[{step.relationship}]</span> →{" "}
                <span className="text-[#0D9488] font-medium">{step.to_node}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Vector Hits vs Graph Proximity Boost */}
      {latestResponse.top_k_telemetry?.length > 0 && (
        <div className="rounded-2xl bg-[#FFFFFF] border border-[#E2E8F0] p-4 shadow-sm">
          <p className="flex items-center gap-1.5 font-semibold text-[#0F172A] mb-2.5">
            <Cpu className="w-3.5 h-3.5 text-[#4F46E5]" />
            Vector Similarity vs. Graph Boost
          </p>
          <div className="space-y-1.5 font-mono text-[11px] tabular-nums">
            {latestResponse.top_k_telemetry.map((hit, idx) => (
              <div
                key={hit.chunk_id}
                className="rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] px-2.5 py-2 flex items-center justify-between"
              >
                <span className="text-[#0F172A] font-medium">
                  #{idx + 1} · p.{hit.page_number} §{hit.clause_id}
                </span>
                <span className="text-[#059669]">
                  vec {hit.vector_score} | grp {hit.graph_score}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
