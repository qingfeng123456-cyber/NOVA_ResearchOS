import test from "node:test";
import assert from "node:assert/strict";
import { normalizeGraph } from "../../web/js/evidence_galaxy.js";

test("legacy paper-to-claim edge expands only recorded passage provenance", () => {
  const graph = {
    run_id: "legacy",
    nodes: [
      { node_id: "p1", node_type: "paper", label: "Teaching card", status: "synthetic", metadata: { synthetic: true } },
      { node_id: "c1", node_type: "claim", label: "Scoped claim", status: "qualified", metadata: {} },
    ],
    edges: [
      { edge_id: "e1", source: "p1", target: "c1", relation: "contradicts", provenance: { paper_id: "p1", passage_id: "s1", evidence_id: "p1:s1", passage: "Exact counterexample", locator: "table-2" }, confidence: 0.8 },
    ],
  };
  const result = normalizeGraph(graph);
  const passage = result.nodes.find(node => node.node_type === "passage");
  assert.equal(passage.node_id, "passage:p1:s1");
  assert.equal(passage.label, "Exact counterexample");
  assert.equal(passage.status, "synthetic");
  assert.equal(result.edges.find(edge => edge.relation === "contradicts").source, passage.node_id);
  assert.equal(result.edges.find(edge => edge.relation === "contains").target, passage.node_id);
  assert.equal(graph.nodes.length, 2, "normalization must not mutate the stored graph");
});

test("modern passage graph remains unchanged and missing passage is not invented", () => {
  const modern = { nodes: [{ node_id: "p1", node_type: "paper" }, { node_id: "passage:p1:s1", node_type: "passage" }], edges: [{ edge_id: "contains", source: "p1", target: "passage:p1:s1", relation: "contains", provenance: {} }] };
  assert.equal(normalizeGraph(modern).nodes.length, 2);
  assert.equal(normalizeGraph(modern).edges.length, 1);
  const unsupported = { nodes: [{ node_id: "p1", node_type: "paper" }, { node_id: "c1", node_type: "claim" }], edges: [{ edge_id: "e", source: "p1", target: "c1", relation: "supports", provenance: {} }] };
  assert.equal(normalizeGraph(unsupported).nodes.length, 2);
  assert.equal(normalizeGraph(unsupported).edges.length, 0);
  assert.equal(normalizeGraph(unsupported).unlocatedEdges, 1);
});
