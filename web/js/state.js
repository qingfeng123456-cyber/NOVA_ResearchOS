export const state = {
  runId: null,
  runStatus: "waiting",
  events: [],
  agents: new Map(),
  messages: new Map(),
  broadcasts: 0,
  nodes: new Map(),

  reset(runId) {
    this.runId = runId;
    this.runStatus = "waiting";
    this.events = [];
    this.agents.clear();
    this.messages.clear();
    this.broadcasts = 0;
    this.nodes.clear();
  },

  updateAgent(role, changes) {
    if (!role) return;
    const previous = this.agents.get(role) || { status: "ready", completedNodes: 0, challenges: 0 };
    this.agents.set(role, { ...previous, ...changes });
  },

  apply(event) {
    this.events.push(event);
    const kind = event.event_type;
    const payload = event.payload || {};

    if (kind === "run_started") this.runStatus = "running";
    if (kind === "run_completed") this.runStatus = "completed";
    if (kind === "run_failed") this.runStatus = "failed";

    if (kind === "agent_joined") this.updateAgent(event.agent, { status: "ready" });
    if (kind === "agent_left") {
      this.updateAgent(event.agent, { status: payload.status === "completed" ? "completed" : "left" });
    }
    if (kind === "node_started") {
      this.updateAgent(event.agent, { status: "running" });
      this.nodes.set(event.node_id, {
        id: event.node_id,
        title: payload.title,
        dependencies: payload.dependencies || [],
        status: "running",
        agent: event.agent,
      });
    }
    if (kind === "node_completed") {
      const previous = this.agents.get(event.agent);
      if (previous) this.updateAgent(event.agent, { status: "ready", completedNodes: previous.completedNodes + 1 });
      const node = this.nodes.get(event.node_id);
      if (node) node.status = "completed";
    }
    if (kind === "node_skipped" && event.node_id) {
      const node = this.nodes.get(event.node_id);
      if (node) node.status = "skipped";
      else this.nodes.set(event.node_id, {
        id: event.node_id, title: event.node_id, dependencies: [], status: "skipped", agent: event.agent,
      });
    }
    if (kind === "audit_challenge") {
      const previous = this.agents.get(event.agent);
      this.updateAgent(event.agent, { status: "challenge", challenges: (previous?.challenges || 0) + 1 });
    }
    if (kind === "agent_message") {
      const sender = payload.sender || event.agent;
      const recipient = payload.recipient;
      if (recipient === "team") {
        this.broadcasts += 1;
      } else if (sender && recipient && sender !== recipient) {
        const key = `${sender}\u0000${recipient}`;
        const previous = this.messages.get(key);
        this.messages.set(key, {
          sender, recipient,
          count: (previous?.count || 0) + 1,
          type: payload.message_type || "message",
          summary: payload.summary || "structured handoff",
        });
      }
    }
  },
};
