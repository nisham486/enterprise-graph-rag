import React, { useEffect, useMemo, useRef } from "react";
import cytoscape from "cytoscape";
import {
  Filter,
  Maximize2,
  Minimize2,
  Network,
  Scan,
  X,
} from "lucide-react";
import { useCopilotStore } from "../store/useCopilotStore";

const NODE_COLORS = {
  Entity: "#4F46E5", // Indigo
  Clause: "#0D9488", // Teal
  Penalty: "#D97706", // Amber
  Exception: "#E11D48", // Rose
  Policy: "#059669", // Emerald
};

const RELATIONSHIPS = [
  "ALL",
  "GOVERNS",
  "OVERRIDES",
  "EXCLUDES",
  "REQUIRES",
  "TRIGGERS_PENALTY",
  "REFERENCES",
];

export default function GraphCanvas() {
  const containerRef = useRef(null);
  const cyRef = useRef(null);

  const {
    graphNodes,
    graphEdges,
    adjacencyList,
    activeNodeIds,
    activeEdges,
    latestResponse,
    traversalAlgo,
    relationshipFilter,
    setRelationshipFilter,
    selectedNode,
    setSelectedNode,
    focusedPane,
    toggleFocusPane,
  } = useCopilotStore();

  const filteredEdges = useMemo(() => {
    if (relationshipFilter === "ALL") return graphEdges;
    return graphEdges.filter((e) => e.relationship === relationshipFilter);
  }, [graphEdges, relationshipFilter]);

  // Compute incoming + outgoing edges for the selected node
  const selectedAdjacency = useMemo(() => {
    if (!selectedNode) return { outgoing: [], incoming: [] };
    const outgoing = adjacencyList[selectedNode.id] || [];
    const incoming = [];
    Object.entries(adjacencyList).forEach(([src, edges]) => {
      edges.forEach((edge) => {
        if (edge.target === selectedNode.id) {
          incoming.push({ source: src, ...edge });
        }
      });
    });
    return { outgoing, incoming };
  }, [selectedNode, adjacencyList]);

  useEffect(() => {
    if (!containerRef.current) return;

    const activeNodeSet = new Set(activeNodeIds);
    const activeEdgeSet = new Set(
      activeEdges.map((e) => `${e.source}->${e.target}:${e.relationship}`)
    );

    const elements = [
      ...graphNodes.map((n) => ({
        data: {
          id: n.id,
          label: n.label,
          node_type: n.node_type,
          clause_id: n.clause_id || "",
          page_number: n.page_number || "",
          isActive: activeNodeSet.has(n.id) ? "yes" : "no",
        },
      })),
      ...filteredEdges.map((e, idx) => ({
        data: {
          id: `e_${idx}_${e.source}_${e.target}`,
          source: e.source,
          target: e.target,
          relationship: e.relationship,
          isActive: activeEdgeSet.has(`${e.source}->${e.target}:${e.relationship}`)
            ? "yes"
            : "no",
        },
      })),
    ];

    const cy = cytoscape({
      container: containerRef.current,
      elements,
      style: [
        {
          selector: "node",
          style: {
            label: "data(label)",
            "font-size": "10px",
            "font-family": "Plus Jakarta Sans, sans-serif",
            "font-weight": 600,
            color: "#0F172A",
            "text-valign": "bottom",
            "text-margin-y": 6,
            "text-background-color": "#FFFFFF",
            "text-background-opacity": 0.9,
            "text-background-padding": "3px",
            "text-border-width": 1,
            "text-border-color": "#E2E8F0",
            "text-border-opacity": 1,
            width: 28,
            height: 28,
            "background-color": (ele) =>
              NODE_COLORS[ele.data("node_type")] || "#4F46E5",
            "border-width": 2,
            "border-color": "#FFFFFF",
          },
        },
        {
          selector: 'node[isActive = "yes"]',
          style: {
            width: 36,
            height: 36,
            "border-width": 3,
            "border-color": "#059669",
          },
        },
        {
          selector: "edge",
          style: {
            width: 1.5,
            "line-color": "#CBD5E1",
            "target-arrow-color": "#94A3B8",
            "target-arrow-shape": "triangle",
            "curve-style": "bezier",
            label: "data(relationship)",
            "font-size": "8px",
            "font-family": "JetBrains Mono, monospace",
            color: "#64748B",
            "text-background-color": "#F8FAFC",
            "text-background-opacity": 0.85,
            "text-background-padding": "2px",
            "text-rotation": "autorotate",
          },
        },
        {
          selector: 'edge[isActive = "yes"]',
          style: {
            width: 3,
            "line-color": "#4F46E5",
            "target-arrow-color": "#4F46E5",
            color: "#4F46E5",
            "font-weight": 600,
          },
        },
      ],
      layout: {
        name: "cose",
        animate: false,
        nodeRepulsion: 7500,
        idealEdgeLength: 100,
        padding: 32,
      },
    });

    cy.on("tap", "node", (evt) => {
      setSelectedNode(evt.target.data());
    });

    cyRef.current = cy;
    return () => {
      cy.destroy();
    };
  }, [graphNodes, filteredEdges, activeNodeIds, activeEdges, setSelectedNode]);

  const handleFit = () => {
    cyRef.current?.fit(undefined, 28);
  };

  const graphPath = latestResponse?.graph_path || [];

  return (
    <section className="relative flex flex-col h-full bg-[#F8FAFC] border-r border-[#E2E8F0]">
      {/* Canvas Header Controls */}
      <div className="px-4 py-3 border-b border-[#E2E8F0] bg-[#FFFFFF] flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Network className="w-4 h-4 text-[#0D9488]" />
          <h2 className="text-xs font-semibold uppercase tracking-wider text-[#0F172A]">
            Knowledge Graph &amp; Traversal
          </h2>
        </div>

        <div className="flex items-center gap-2">
          {/* Edge Type Filter */}
          <div className="flex items-center gap-1.5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg px-2.5 py-1">
            <Filter className="w-3 h-3 text-[#475569]" />
            <select
              value={relationshipFilter}
              onChange={(e) => setRelationshipFilter(e.target.value)}
              className="bg-transparent text-[11px] font-mono text-[#0F172A] focus:outline-none cursor-pointer"
            >
              {RELATIONSHIPS.map((rel) => (
                <option key={rel} value={rel}>
                  {rel}
                </option>
              ))}
            </select>
          </div>

          <button
            onClick={handleFit}
            className="p-1.5 rounded-lg bg-[#FFFFFF] hover:bg-[#F1F5F9] border border-[#E2E8F0] text-[#475569] transition-colors"
            title="Fit Graph to Screen"
          >
            <Scan className="w-3.5 h-3.5" />
          </button>

          <button
            onClick={() => toggleFocusPane("graph")}
            className="p-1.5 rounded-lg bg-[#FFFFFF] hover:bg-[#F1F5F9] border border-[#E2E8F0] text-[#475569] transition-colors"
            title={focusedPane === "graph" ? "Restore 3-column view" : "Expand Graph pane"}
          >
            {focusedPane === "graph" ? (
              <Minimize2 className="w-3.5 h-3.5" />
            ) : (
              <Maximize2 className="w-3.5 h-3.5" />
            )}
          </button>
        </div>
      </div>

      {/* Active Multi-Hop Step Badges Bar */}
      {graphPath.length > 0 && (
        <div className="px-4 py-2 bg-[#FFFFFF] border-b border-[#E2E8F0] flex items-center gap-2 overflow-x-auto">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-[#4F46E5] shrink-0">
            {traversalAlgo} Path:
          </span>
          <div className="flex items-center gap-1.5 text-[11px] font-mono shrink-0">
            {graphPath.slice(0, 5).map((step, i) => (
              <React.Fragment key={i}>
                <span className="rounded-md bg-indigo-50 border border-indigo-200 px-2 py-0.5 text-[#4F46E5] font-medium tabular-nums">
                  Hop {i + 1}: {step.from_node} → {step.to_node}
                </span>
              </React.Fragment>
            ))}
          </div>
        </div>
      )}

      {/* Cytoscape Canvas */}
      <div className="relative flex-1">
        <div ref={containerRef} className="w-full h-full" />

        {/* Legend Overlay */}
        <div className="absolute bottom-3 left-3 rounded-xl bg-[#FFFFFF]/95 backdrop-blur border border-[#E2E8F0] px-3 py-2 shadow-sm flex flex-wrap items-center gap-3 text-[11px]">
          <span className="flex items-center gap-1.5 text-[#475569] font-medium">
            <span className="w-2.5 h-2.5 rounded-full bg-[#4F46E5]" /> Entity
          </span>
          <span className="flex items-center gap-1.5 text-[#475569] font-medium">
            <span className="w-2.5 h-2.5 rounded-full bg-[#0D9488]" /> Clause
          </span>
          <span className="flex items-center gap-1.5 text-[#475569] font-medium">
            <span className="w-2.5 h-2.5 rounded-full bg-[#D97706]" /> Penalty
          </span>
          <span className="flex items-center gap-1.5 text-[#475569] font-medium">
            <span className="w-2.5 h-2.5 rounded-full bg-[#E11D48]" /> Exception
          </span>
          <span className="flex items-center gap-1.5 text-[#059669] font-semibold">
            <span className="w-2.5 h-2.5 rounded-full border-2 border-[#059669] bg-indigo-100" />
            Active Path
          </span>
        </div>

        {/* Selected Node Adjacency List Inspector */}
        {selectedNode && (
          <div className="absolute top-3 right-3 w-80 rounded-2xl bg-[#FFFFFF]/95 backdrop-blur border border-[#E2E8F0] p-4 shadow-lg text-xs">
            <div className="flex items-start justify-between gap-2">
              <div>
                <span className="inline-block rounded-full bg-[#F1F5F9] px-2 py-0.5 text-[10px] font-mono font-semibold uppercase text-[#4F46E5]">
                  {selectedNode.node_type}
                </span>
                <h3 className="mt-1 text-sm font-bold text-[#0F172A]">
                  {selectedNode.label}
                </h3>
              </div>
              <button
                onClick={() => setSelectedNode(null)}
                className="p-1 rounded-md hover:bg-[#F1F5F9] text-[#94A3B8] hover:text-[#0F172A]"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {selectedNode.page_number && (
              <p className="mt-1 text-[11px] font-mono text-[#475569] tabular-nums">
                Page {selectedNode.page_number} · Clause {selectedNode.clause_id || "—"}
              </p>
            )}

            {/* Outgoing & Incoming Adjacency Lists */}
            <div className="mt-3 pt-3 border-t border-[#E2E8F0] space-y-3 max-h-56 overflow-y-auto">
              <div>
                <p className="text-[10px] font-semibold uppercase tracking-wider text-[#94A3B8] mb-1.5 tabular-nums">
                  Outgoing Edges ({selectedAdjacency.outgoing.length})
                </p>
                {selectedAdjacency.outgoing.length === 0 ? (
                  <p className="text-[11px] text-[#94A3B8]">None</p>
                ) : (
                  <div className="space-y-1 font-mono text-[11px]">
                    {selectedAdjacency.outgoing.map((edge, i) => (
                      <div
                        key={i}
                        className="rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] px-2.5 py-1 text-[#0F172A]"
                      >
                        <span className="text-[#4F46E5]">[{edge.relationship}]</span>{" "}
                        → <span className="text-[#0D9488]">{edge.target}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div>
                <p className="text-[10px] font-semibold uppercase tracking-wider text-[#94A3B8] mb-1.5 tabular-nums">
                  Incoming Edges ({selectedAdjacency.incoming.length})
                </p>
                {selectedAdjacency.incoming.length === 0 ? (
                  <p className="text-[11px] text-[#94A3B8]">None</p>
                ) : (
                  <div className="space-y-1 font-mono text-[11px]">
                    {selectedAdjacency.incoming.map((edge, i) => (
                      <div
                        key={i}
                        className="rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] px-2.5 py-1 text-[#0F172A]"
                      >
                        <span className="text-[#0D9488]">{edge.source}</span>{" "}
                        <span className="text-[#4F46E5]">[{edge.relationship}]</span> →
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
