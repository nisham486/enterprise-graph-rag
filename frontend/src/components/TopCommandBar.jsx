import React, { useRef } from "react";
import {
  Database,
  FileUp,
  GitBranch,
  Layers,
  Loader2,
  Minus,
  Plus,
  ShieldCheck,
} from "lucide-react";
import { useCopilotStore } from "../store/useCopilotStore";

export default function TopCommandBar() {
  const {
    backendHealthy,
    policies,
    activePolicyId,
    setActivePolicyId,
    traversalAlgo,
    setTraversalAlgo,
    maxHops,
    setMaxHops,
    loadSampleCorpus,
    uploadPdf,
    isIngesting,
    graphNodes,
    graphEdges,
  } = useCopilotStore();

  const fileInputRef = useRef(null);

  const handleFileChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      await uploadPdf(file);
    } finally {
      e.target.value = "";
    }
  };

  return (
    <header className="h-16 shrink-0 border-b border-[#E2E8F0] bg-[#FFFFFF] px-5 flex items-center justify-between gap-4">
      {/* Brand + Health Pill */}
      <div className="flex items-center gap-3.5">
        <div className="h-9 w-9 rounded-xl bg-indigo-50 border border-indigo-200 flex items-center justify-center text-[#4F46E5]">
          <ShieldCheck className="w-5 h-5" />
        </div>
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-sm font-bold tracking-tight text-[#0F172A]">
              Enterprise Graph-RAG &amp; Citation Copilot
            </h1>
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium tabular-nums ${
                backendHealthy
                  ? "bg-[#ECFDF5] border-emerald-200 text-[#059669]"
                  : "bg-[#FFFBEB] border-amber-200 text-[#B45309]"
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  backendHealthy ? "bg-[#059669]" : "bg-[#B45309] animate-pulse"
                }`}
              />
              {backendHealthy ? "Index Healthy" : "Connecting"}
            </span>
          </div>
          <p className="text-xs text-[#475569] tabular-nums">
            {policies.length} Policies · {graphNodes.length} Graph Nodes ·{" "}
            {graphEdges.length} Directed Edges
          </p>
        </div>
      </div>

      {/* Controls */}
      <div className="flex items-center gap-2.5 flex-wrap">
        {/* Policy Switcher */}
        <div className="flex items-center gap-1.5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg px-2.5 py-1.5 hover:border-[#CBD5E1] transition-colors">
          <Layers className="w-3.5 h-3.5 text-[#475569]" />
          <select
            value={activePolicyId}
            onChange={(e) => setActivePolicyId(e.target.value)}
            className="bg-transparent text-xs font-medium text-[#0F172A] focus:outline-none cursor-pointer"
          >
            <option value="ALL">All Policy Corpora</option>
            {policies.map((p) => (
              <option key={p.policy_id} value={p.policy_id}>
                {p.policy_name} ({p.page_count}p)
              </option>
            ))}
          </select>
        </div>

        {/* BFS / DFS Pill Toggle */}
        <div className="flex items-center bg-[#F1F5F9] border border-[#E2E8F0] rounded-lg p-0.5">
          <GitBranch className="w-3.5 h-3.5 text-[#4F46E5] mx-1.5" />
          {["BFS", "DFS"].map((algo) => (
            <button
              key={algo}
              onClick={() => setTraversalAlgo(algo)}
              className={`px-2.5 py-1 rounded-md text-xs font-mono font-medium transition-all ${
                traversalAlgo === algo
                  ? "bg-[#FFFFFF] text-[#4F46E5] shadow-sm border border-[#E2E8F0]"
                  : "text-[#475569] hover:text-[#0F172A]"
              }`}
              title={
                algo === "BFS"
                  ? "Breadth-First Shortest Rule Path"
                  : "Depth-First Cycle-Safe Exception Chain"
              }
            >
              {algo}
            </button>
          ))}
        </div>

        {/* Max Hops Stepper (1–5) */}
        <div className="flex items-center gap-1.5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg px-2 py-1">
          <span className="text-[11px] font-medium text-[#475569]">Max Hops</span>
          <button
            onClick={() => setMaxHops(maxHops - 1)}
            disabled={maxHops <= 1}
            className="p-0.5 rounded hover:bg-[#E2E8F0] text-[#475569] disabled:opacity-40 transition-colors"
            aria-label="Decrease max hops"
          >
            <Minus className="w-3 h-3" />
          </button>
          <span className="w-4 text-center font-mono text-xs font-semibold text-[#0F172A] tabular-nums">
            {maxHops}
          </span>
          <button
            onClick={() => setMaxHops(maxHops + 1)}
            disabled={maxHops >= 5}
            className="p-0.5 rounded hover:bg-[#E2E8F0] text-[#475569] disabled:opacity-40 transition-colors"
            aria-label="Increase max hops"
          >
            <Plus className="w-3 h-3" />
          </button>
        </div>

        {/* Load Sample Policies */}
        <button
          onClick={loadSampleCorpus}
          disabled={isIngesting}
          className="inline-flex items-center gap-1.5 rounded-lg bg-[#FFFFFF] hover:bg-[#F8FAFC] border border-[#E2E8F0] hover:border-[#CBD5E1] px-3 py-1.5 text-xs font-medium text-[#0F172A] shadow-sm transition-all disabled:opacity-50"
        >
          {isIngesting ? (
            <Loader2 className="w-3.5 h-3.5 animate-spin text-[#4F46E5]" />
          ) : (
            <Database className="w-3.5 h-3.5 text-[#4F46E5]" />
          )}
          Load Sample Policies
        </button>

        {/* Upload Policy PDF */}
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,application/pdf"
          onChange={handleFileChange}
          className="hidden"
        />
        <button
          onClick={() => fileInputRef.current?.click()}
          disabled={isIngesting}
          className="inline-flex items-center gap-1.5 rounded-lg bg-[#4F46E5] hover:bg-indigo-700 px-3.5 py-1.5 text-xs font-semibold text-white shadow-sm transition-all disabled:opacity-50"
        >
          <FileUp className="w-3.5 h-3.5" />
          Upload Policy PDF
        </button>
      </div>
    </header>
  );
}
