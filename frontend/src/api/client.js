async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(path, {
      ...options,
      headers: {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
      },
    });
  } catch {
    throw new Error("Unable to reach DesignMate. Check that the API server is running.");
  }

  if (!response.ok) {
    let message = `Request failed (${response.status}).`;
    try {
      const payload = await response.json();
      if (typeof payload.detail === "string") {
        message = payload.detail;
      } else if (Array.isArray(payload.detail)) {
        message = payload.detail
          .map((issue) => {
            const field = Array.isArray(issue.loc) ? issue.loc.at(-1) : "";
            const label = field ? `${String(field).replaceAll("_", " ")}: ` : "";
            return `${label}${issue.msg || "Invalid value."}`;
          })
          .join(" ");
      }
    } catch {
      // Keep the status-based error when the response is not JSON.
    }
    throw new Error(message);
  }

  return response.status === 204 ? null : response.json();
}

export const api = {
  getProjects: () => request("/api/projects"),
  createProject: (project) =>
    request("/api/projects", { method: "POST", body: JSON.stringify(project) }),
  getProject: (projectId) => request(`/api/projects/${projectId}`),
  updateProject: (projectId, project) =>
    request(`/api/projects/${projectId}`, { method: "PUT", body: JSON.stringify(project) }),
  deleteProject: (projectId) =>
    request(`/api/projects/${projectId}`, { method: "DELETE" }),
  getDesignOutputs: () => request("/api/design-outputs"),
  getProjectOutputs: (projectId) => request(`/api/design-outputs?project_id=${encodeURIComponent(projectId)}`),
  saveDesignOutput: (output) =>
    request("/api/design-outputs", { method: "POST", body: JSON.stringify(output) }),
  askAssistant: (prompt) =>
    request("/api/assistant", { method: "POST", body: JSON.stringify({ prompt }) }),
  generateProductBrief: (payload) =>
    request("/api/generate/brief", { method: "POST", body: JSON.stringify(payload) }),
  generateUserPersona: (payload) =>
    request("/api/generate/persona", { method: "POST", body: JSON.stringify(payload) }),
  generateUserFlow: (payload) =>
    request("/api/generate/flow", { method: "POST", body: JSON.stringify(payload) }),
  generateUsabilityReview: (payload) =>
    request("/api/generate/review", { method: "POST", body: JSON.stringify(payload) }),
  queryKnowledge: (question, topK = 5) =>
    request("/api/knowledge/query", {
      method: "POST",
      body: JSON.stringify({ question, top_k: topK }),
    }),
  getKnowledgeSources: () => request("/api/knowledge/sources"),
  reindexKnowledge: () =>
    request("/api/knowledge/reindex", { method: "POST" }),
  getStatus: () => request("/api/status"),
};
