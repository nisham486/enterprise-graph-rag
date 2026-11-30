import React from "react";
import { AlertTriangle, ArrowUpRight } from "lucide-react";

export default function HallucinationFallbackCard({ detail, onSuggestClick }) {
  if (!detail) return null;

  const pct = Math.round((detail.grounding_score || 0) * 100);

  return (
    <div className="mt-3 rounded-xl border border-amber-200 bg-[#FFFBEB] p-4 text-xs">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2 text-[#B45309] font-semibold">
          <AlertTriangle className="w-4 h-4 shrink-0 text-[#B45309]" />
          <span>Abstained: Insufficient Grounded Evidence</span>
        </div>
        <span className="rounded-full bg-amber-100 border border-amber-200 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-[#B45309] tabular-nums">
          Grounding {pct}%
        </span>
      </div>

      <p className="mt-2 text-[#475569] leading-relaxed">{detail.message}</p>

      {detail.missing_entities?.length > 0 && (
        <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
          <span className="text-[11px] font-medium text-[#B45309]">
            Unmapped Terms:
          </span>
          {detail.missing_entities.map((term) => (
            <span
              key={term}
              className="rounded-md bg-[#FFFFFF] border border-amber-200 px-2 py-0.5 font-mono text-[11px] text-[#B45309]"
            >
              {term}
            </span>
          ))}
        </div>
      )}

      {detail.suggested_closest_clauses?.length > 0 && (
        <div className="mt-3 pt-3 border-t border-amber-200/80">
          <p className="text-[11px] font-medium text-[#475569] mb-2">
            Closest Matched Policy Clauses (Click to Inspect):
          </p>
          <div className="flex flex-wrap gap-1.5">
            {detail.suggested_closest_clauses.map((clause) => (
              <button
                key={clause}
                onClick={() =>
                  onSuggestClick(`Explain ${clause} obligations and exceptions`)
                }
                className="inline-flex items-center gap-1 rounded-lg bg-[#FFFFFF] hover:bg-amber-50 border border-amber-200 px-2.5 py-1 text-[11px] font-medium text-[#0F172A] shadow-sm transition-colors"
              >
                <span>{clause}</span>
                <ArrowUpRight className="w-3 h-3 text-[#B45309]" />
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
