async function request(path, options = {}) {
  const response = await fetch(path, { headers: { "Content-Type": "application/json", ...(options.headers || {}) }, ...options });
  if (!response.ok) throw new Error(`${response.status} ${await response.text()}`);
  return response.json();
}
export const api = {
  startDemo: (kind, policy, query, collaboration) => request(
    `/api/tasks/demo/${kind}?policy=${encodeURIComponent(policy)}`,
    { method: "POST", body: JSON.stringify({ query, collaboration }) },
  ),
  run: id => request(`/api/runs/${id}`),
  events: (id, after = -1) => request(`/api/runs/${id}/events?after=${after}`),
  graph: id => request(`/api/runs/${id}/graph`),
  report: id => request(`/api/runs/${id}/report`),
  evaluation: id => request(`/api/runs/${id}/evaluation`),
  evolution: () => request("/api/evolution/versions"),
  compare: () => request("/api/benchmark/compare/latest?baseline=v0&candidate=production&split=test"),
};
