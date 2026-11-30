import axios from "axios";

const apiClient = axios.create({
  baseURL: "/api/v1",
  timeout: 30000,
});

export const fetchHealth = async () => {
  const { data } = await apiClient.get("/health");
  return data;
};

export const fetchPolicies = async () => {
  const { data } = await apiClient.get("/policies");
  return data;
};

export const ingestSamplePolicies = async (reset = false) => {
  const { data } = await apiClient.post("/ingest", null, {
    params: { seed_defaults: true, reset },
  });
  return data;
};

export const uploadPolicyPdf = async (file, reset = false) => {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await apiClient.post("/ingest", formData, {
    params: { reset },
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
};

export const fetchGraphSchema = async () => {
  const { data } = await apiClient.get("/graph/schema");
  return data;
};

export const fetchNodeNeighbors = async (nodeId) => {
  const { data } = await apiClient.get(`/graph/neighbors/${encodeURIComponent(nodeId)}`);
  return data;
};

export const runCopilotQuery = async ({ query, max_hops, traversal_algo, policy_id }) => {
  const { data } = await apiClient.post("/query", {
    query,
    max_hops,
    traversal_algo,
    policy_id: policy_id === "ALL" ? null : policy_id,
  });
  return data;
};

export const fetchDocumentPage = async (policyId, pageNum, clauseId = null) => {
  const { data } = await apiClient.get(
    `/document/page/${encodeURIComponent(policyId)}/${pageNum}`,
    { params: clauseId ? { clause_id: clauseId } : {} }
  );
  return data;
};
