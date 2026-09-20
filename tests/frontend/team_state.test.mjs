import test from "node:test";
import assert from "node:assert/strict";
import { state } from "../../web/js/state.js";

const event = (event_type, agent, payload = {}, node_id = null) =>
  ({ event_type, agent, payload, node_id });

test("completed agent departure remains a visible completed state", () => {
  state.reset("run_a");
  state.apply(event("agent_joined", "director"));
  state.apply(event("node_started", "director", { title: "Profile", dependencies: [] }, "profile"));
  assert.equal(state.agents.get("director").status, "running");
  state.apply(event("node_completed", "director", {}, "profile"));
  state.apply(event("agent_left", "director", { status: "completed" }));
  state.apply(event("run_completed", "director"));
  assert.equal(state.agents.get("director").status, "completed");
  assert.equal(state.agents.get("director").completedNodes, 1);
  assert.equal(state.runStatus, "completed");
});

test("only directed messages create team edges; broadcasts stay separate", () => {
  state.reset("run_b");
  state.apply(event("agent_message", "director", { sender: "director", recipient: "team", message_type: "assignment" }));
  state.apply(event("agent_message", "literature_scout", { sender: "literature_scout", recipient: "evidence_auditor", message_type: "evidence", summary: "handed off evidence" }));
  state.apply(event("agent_message", "literature_scout", { sender: "literature_scout", recipient: "evidence_auditor", message_type: "evidence" }));
  state.apply(event("agent_message", "literature_scout", { sender: "literature_scout", recipient: "literature_scout", message_type: "note" }));
  assert.equal(state.broadcasts, 1);
  assert.equal(state.messages.size, 1);
  assert.equal(state.messages.get("literature_scout\u0000evidence_auditor").count, 2);
  state.reset("run_c");
  assert.equal(state.broadcasts, 0);
  assert.equal(state.messages.size, 0);
});

test("a challenged Reviewer keeps its audit marker after completing", () => {
  state.reset("run_d");
  state.apply(event("agent_joined", "reviewer"));
  state.apply(event("node_started", "reviewer", { title: "Review", dependencies: [] }, "review"));
  state.apply(event("audit_challenge", "reviewer"));
  state.apply(event("node_completed", "reviewer", {}, "review"));
  state.apply(event("agent_left", "reviewer", { status: "completed" }));
  assert.equal(state.agents.get("reviewer").status, "completed");
  assert.equal(state.agents.get("reviewer").challenges, 1);
});
