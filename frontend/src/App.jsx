import React, { useEffect } from "react";
import { CheckCircle2, AlertTriangle } from "lucide-react";
import TopCommandBar from "./components/TopCommandBar";
import CopilotStream from "./components/CopilotStream";
import GraphCanvas from "./components/GraphCanvas";
import CitationInspector from "./components/CitationInspector";
import { useCopilotStore } from "./store/useCopilotStore";

export default function App() {
  const initializeWorkspace = useCopilotStore((s) => s.initializeWorkspace);
  const focusedPane = useCopilotStore((s) => s.focusedPane);
  const toast = useCopilotStore((s) => s.toast);

  useEffect(() => {
    initializeWorkspace();
  }, [initializeWorkspace]);

  return (
    <div className="h-screen w-screen flex flex-col bg-[#F8FAFC] text-[#0F172A] overflow-hidden">
      <TopCommandBar />

      {/* 3-Column Responsive Workspace with Focus/Collapse Toggles */}
      <main className="flex-1 grid grid-cols-1 lg:grid-cols-12 min-h-0">
        {(!focusedPane || focusedPane === "copilot") && (
          <div
            className={`${
              focusedPane === "copilot" ? "lg:col-span-12" : "lg:col-span-4"
            } min-h-0 h-full`}
          >
            <CopilotStream />
          </div>
        )}

        {(!focusedPane || focusedPane === "graph") && (
          <div
            className={`${
              focusedPane === "graph" ? "lg:col-span-12" : "lg:col-span-5"
            } min-h-0 h-full`}
          >
            <GraphCanvas />
          </div>
        )}

        {(!focusedPane || focusedPane === "inspector") && (
          <div
            className={`${
              focusedPane === "inspector" ? "lg:col-span-12" : "lg:col-span-3"
            } min-h-0 h-full`}
          >
            <CitationInspector />
          </div>
        )}
      </main>

      {/* Subtle Toast Notification */}
      {toast && (
        <div
          className={`fixed bottom-5 right-5 z-50 flex items-center gap-2 rounded-xl border px-4 py-2.5 text-xs font-medium shadow-lg transition-all ${
            toast.tone === "amber"
              ? "bg-[#FFFBEB] border-amber-200 text-[#B45309]"
              : "bg-[#ECFDF5] border-emerald-200 text-[#059669]"
          }`}
        >
          {toast.tone === "amber" ? (
            <AlertTriangle className="w-4 h-4" />
          ) : (
            <CheckCircle2 className="w-4 h-4" />
          )}
          <span>{toast.message}</span>
        </div>
      )}
    </div>
  );
}
