import { create } from "zustand";
import {
  fetchDocumentPage,
  fetchGraphSchema,
  fetchHealth,
  fetchPolicies,
  ingestSamplePolicies,
  runCopilotQuery,
  uploadPolicyPdf,
} from "../services/api";

export const useCopilotStore = create((set, get) => ({
  // Backend & Corpus State
  backendHealthy: false,
  policies: [],
  activePolicyId: "ALL",
  isLoadingInit: false,
  isIngesting: false,

  // Query & Traversal Controls
  traversalAlgo: "BFS",
  maxHops: 3,
  relationshipFilter: "ALL",
  isQuerying: false,
  messages: [],
  latestResponse: null,

  // Graph State
  graphNodes: [],
  graphEdges: [],
  adjacencyList: {},
  activeNodeIds: [],
  activeEdges: [],
  selectedNode: null,

  // Inspector & Telemetry State
  rightTab: "document", // "document" | "telemetry"
  documentPage: null,
  activeCitation: null,
  isLoadingPage: false,

  // Workspace Layout & Toast
  focusedPane: null, // null | "copilot" | "graph" | "inspector"
  toast: null,

  // Actions
  setActivePolicyId: (policyId) => set({ activePolicyId: policyId }),
  setTraversalAlgo: (algo) => set({ traversalAlgo: algo }),
  setMaxHops: (hops) => set({ maxHops: Math.min(5, Math.max(1, hops)) }),
  setRelationshipFilter: (rel) => set({ relationshipFilter: rel }),
  setRightTab: (tab) => set({ rightTab: tab }),
  setSelectedNode: (node) => set({ selectedNode: node }),
  toggleFocusPane: (pane) =>
    set((state) => ({ focusedPane: state.focusedPane === pane ? null : pane })),

  showToast: (message, tone = "success") => {
    set({ toast: { message, tone, id: Date.now() } });
    setTimeout(() => {
      set((state) => (state.toast ? { toast: null } : {}));
    }, 3200);
  },

  initializeWorkspace: async () => {
    set({ isLoadingInit: true });
    try {
      const [health, policiesRes, schema] = await Promise.all([
        fetchHealth(),
        fetchPolicies(),
        fetchGraphSchema(),
      ]);
      const policies = policiesRes.policies || [];
      set({
        backendHealthy: health.status === "healthy",
        policies,
        graphNodes: schema.nodes || [],
        graphEdges: schema.edges || [],
        adjacencyList: schema.adjacency_list || {},
      });
      if (policies.length > 0 && !get().documentPage) {
        await get().openDocumentPage(policies[0].policy_id, 1);
      }
    } catch (err) {
      console.error("Failed to initialize workspace:", err);
      set({ backendHealthy: false });
    } finally {
      set({ isLoadingInit: false });
    }
  },

  loadSampleCorpus: async () => {
    set({ isIngesting: true });
    try {
      await ingestSamplePolicies(true);
      await get().initializeWorkspace();
      get().showToast("Sample policies seeded and indexed into Graph-RAG.");
    } catch (err) {
      get().showToast("Failed to load sample policies.", "amber");
    } finally {
      set({ isIngesting: false });
    }
  },

  uploadPdf: async (file) => {
    set({ isIngesting: true });
    try {
      const res = await uploadPolicyPdf(file, false);
      await get().initializeWorkspace();
      if (res.policies_ingested?.length > 0) {
        const uploaded = res.policies_ingested[0];
        await get().openDocumentPage(uploaded.policy_id, 1);
      }
      get().showToast(`Indexed "${file.name}" into Knowledge Graph.`);
      return res;
    } catch (err) {
      get().showToast(`Failed to upload "${file.name}".`, "amber");
      throw err;
    } finally {
      set({ isIngesting: false });
    }
  },

  submitQuery: async (queryText) => {
    const trimmed = queryText.trim();
    if (!trimmed) return;

    const userMsg = {
      id: `user_${Date.now()}`,
      role: "user",
      content: trimmed,
    };

    set((state) => ({
      isQuerying: true,
      messages: [...state.messages, userMsg],
    }));

    try {
      const { maxHops, traversalAlgo, activePolicyId } = get();
      const response = await runCopilotQuery({
        query: trimmed,
        max_hops: maxHops,
        traversal_algo: traversalAlgo,
        policy_id: activePolicyId,
      });

      const assistantMsg = {
        id: `asst_${Date.now()}`,
        role: "assistant",
        content: response.answer,
        response,
      };

      set((state) => ({
        messages: [...state.messages, assistantMsg],
        latestResponse: response,
        activeNodeIds: response.active_node_ids || [],
        activeEdges: response.active_edges || [],
        rightTab: "document",
      }));

      if (response.citations && response.citations.length > 0) {
        await get().inspectCitation(response.citations[0]);
      }
    } catch (err) {
      console.error("Query failed:", err);
      set((state) => ({
        messages: [
          ...state.messages,
          {
            id: `err_${Date.now()}`,
            role: "assistant",
            content:
              "Unable to reach the Graph-RAG backend. Ensure FastAPI is running on port 8000.",
            isError: true,
          },
        ],
      }));
    } finally {
      set({ isQuerying: false });
    }
  },

  inspectCitation: async (citation) => {
    const clauseNodeId = `Clause ${citation.clause_id}`;
    const matchingNode = get().graphNodes.find((n) => n.id === clauseNodeId);

    set((state) => ({
      activeCitation: citation,
      rightTab: "document",
      selectedNode: matchingNode
        ? {
            id: matchingNode.id,
            label: matchingNode.label,
            node_type: matchingNode.node_type,
            clause_id: matchingNode.clause_id,
            page_number: matchingNode.page_number,
          }
        : state.selectedNode,
      activeNodeIds: state.activeNodeIds.includes(clauseNodeId)
        ? state.activeNodeIds
        : [...state.activeNodeIds, clauseNodeId],
    }));

    await get().openDocumentPage(
      citation.policy_id,
      citation.page_number,
      citation.clause_id
    );
  },

  openDocumentPage: async (policyId, pageNum, clauseId = null) => {
    set({ isLoadingPage: true });
    try {
      const pageData = await fetchDocumentPage(policyId, pageNum, clauseId);
      set({ documentPage: pageData });
    } catch (err) {
      console.error("Failed to fetch document page:", err);
    } finally {
      set({ isLoadingPage: false });
    }
  },
}));
