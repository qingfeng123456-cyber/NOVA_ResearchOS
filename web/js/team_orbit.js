const NS = "http://www.w3.org/2000/svg";
function el(name, attrs = {}) { const node = document.createElementNS(NS, name); Object.entries(attrs).forEach(([k,v]) => node.setAttribute(k,v)); return node; }
const statusLabel = {
  ready: "已加入",
  running: "执行中",
  challenge: "审查提醒",
  completed: "已完成",
  left: "已离队",
};

function positionsFor(roles) {
  if (roles.length === 1) return new Map([[roles[0], { x: 450, y: 102 }]]);
  if (roles.length === 2) return new Map(roles.map((role, index) => [role, { x: index ? 625 : 275, y: 102 }]));
  return new Map(roles.map((role, index) => {
    const angle = (Math.PI * 2 * index / roles.length) - Math.PI / 2;
    return [role, { x: 450 + Math.cos(angle) * 315, y: 105 + Math.sin(angle) * 64 }];
  }));
}

function addMarkers(svg) {
  const defs = el("defs");
  for (const [id, color] of [["team-arrow", "#55d8ff"], ["team-arrow-challenge", "#ff6f91"]]) {
    const marker = el("marker", { id, viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 5, markerHeight: 5, orient: "auto-start-reverse" });
    marker.append(el("path", { d: "M 0 0 L 10 5 L 0 10 z", fill: color }));
    defs.append(marker);
  }
  svg.append(defs);
}

export function renderTeam(svg, state, summary) {
  svg.replaceChildren();
  const entries = [...state.agents.entries()];
  const positions = positionsFor(entries.map(([role]) => role));
  addMarkers(svg);
  if (!entries.length) {
    const waiting = el("text", { x: 450, y: 110, "text-anchor": "middle", class: "team-waiting" });
    waiting.textContent = "等待真实 Agent 加入事件";
    svg.append(waiting);
    summary.textContent = "连线仅表示真实定向消息；团队广播单独计数。";
    return;
  }

  const directMessages = [...state.messages.values()].filter(message =>
    positions.has(message.sender) && positions.has(message.recipient)
  );
  directMessages.forEach(message => {
    const from = positions.get(message.sender), to = positions.get(message.recipient);
    const dx = to.x - from.x, dy = to.y - from.y, distance = Math.hypot(dx, dy);
    if (!distance) return;
    const ux = dx / distance, uy = dy / distance;
    const challenge = message.type === "challenge";
    const edge = el("path", {
      d: `M ${from.x + ux * 28} ${from.y + uy * 28} L ${to.x - ux * 30} ${to.y - uy * 30}`,
      class: `team-message-edge${challenge ? " challenge" : ""}`,
      "marker-end": `url(#${challenge ? "team-arrow-challenge" : "team-arrow"})`,
      "data-sender": message.sender,
      "data-recipient": message.recipient,
      "data-message-count": message.count,
    });
    const title = el("title");
    title.textContent = `${message.sender} → ${message.recipient} · ${message.type} · ${message.count} 条消息 · ${message.summary}`;
    edge.append(title);
    svg.append(edge);
  });

  entries.forEach(([role, info], index) => {
    const { x, y } = positions.get(role);
    const g = el("g", { class: `agent-node ${info.status}`, transform: `translate(${x} ${y})`, "data-role": role });
    const title = el("title");
    title.textContent = `${role.replaceAll("_", " ")} · ${statusLabel[info.status] || info.status} · 完成 ${info.completedNodes} 个节点${info.challenges ? ` · 审查提醒 ${info.challenges} 次` : ""}`;
    g.append(title);
    g.append(el("circle", { r: 24, class: "team-agent-circle" }));
    const initials = role.split("_").map(v => v[0]).join("").toUpperCase();
    const text = el("text", { x: 0, y: 4, "text-anchor": "middle", class: "team-initials" }); text.textContent = initials; g.append(text);
    const label = el("text", { x: 0, y: 39, "text-anchor": "middle", class: "node-label" }); label.textContent = role.replaceAll("_", " "); g.append(label);
    const status = el("text", { x: 0, y: 53, "text-anchor": "middle", class: "team-agent-status" });
    status.textContent = statusLabel[info.status] || info.status;
    g.append(status);
    if (info.challenges) g.append(el("circle", { cx: 18, cy: -18, r: 5, class: "team-challenge-dot" }));
    svg.append(g);
  });

  const completed = entries.filter(([, info]) => info.status === "completed").length;
  const count = directMessages.reduce((total, message) => total + message.count, 0);
  summary.textContent = `${entries.length} Agent · ${completed} 已完成 · ${count} 条定向消息${state.broadcasts ? ` · ${state.broadcasts} 条团队广播` : ""}。箭头仅来自真实消息事件。`;
  svg.setAttribute("aria-label", `${entries.length} 个 Agent，${count} 条真实定向消息，${completed} 个已完成`);
}
