const NS = "http://www.w3.org/2000/svg";
const EVIDENCE_RELATIONS = new Set(["supports", "contradicts", "insufficient"]);
const TYPE_LABEL = { paper: "论文", passage: "证据段落", claim: "科研结论", hypothesis: "研究假设", finding: "实验问题", experiment: "实验" };
const RELATION_LABEL = { contains: "收录段落", supports: "支持", contradicts: "反证", insufficient: "证据不足", motivates: "启发假设", affects: "影响结论", tests: "检验", derived_from: "源自" };
const STATUS_LABEL = { synthetic: "教学合成", source: "来源记录", unverified: "待核验", verified: "已核验", qualified: "需限定", rejected: "已否决", proposed: "待审查", critical: "严重", high: "高风险", medium: "中风险", low: "低风险", info: "提示" };
const CARD_WIDTH = { paper: 150, passage: 160, claim: 180, hypothesis: 180, finding: 220, experiment: 180 };

function el(name, attrs = {}) {
  const node = document.createElementNS(NS, name);
  Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
  return node;
}

// Older persisted runs stored a real passage only in an edge's provenance.
// Expand that recorded provenance for display; never infer a missing passage.
export function normalizeGraph(graph) {
  const nodes = [...(graph.nodes || [])];
  const nodeById = new Map(nodes.map(node => [node.node_id, node]));
  const edges = [];
  const addedContainment = new Set();
  let unlocatedEdges = 0;
  for (const edge of graph.edges || []) {
    const paper = nodeById.get(edge.source);
    const provenance = edge.provenance || {};
    if (EVIDENCE_RELATIONS.has(edge.relation) && paper?.node_type === "paper") {
      if (!provenance.passage_id || !provenance.passage) {
        unlocatedEdges += 1;
        continue;
      }
      const evidenceId = provenance.evidence_id || `${provenance.paper_id || edge.source}:${provenance.passage_id}`;
      const passageId = `passage:${evidenceId}`;
      if (!nodeById.has(passageId)) {
        const passage = {
          node_id: passageId,
          node_type: "passage",
          label: provenance.passage || provenance.locator || evidenceId,
          status: paper.metadata?.synthetic ? "synthetic" : "source",
          metadata: {
            evidence_id: evidenceId,
            paper_id: provenance.paper_id || edge.source,
            passage_id: provenance.passage_id,
            locator: provenance.locator || "",
            synthetic: Boolean(paper.metadata?.synthetic),
            source_url: paper.metadata?.source_url || null,
            span_confidence: edge.confidence,
          },
        };
        nodes.push(passage);
        nodeById.set(passageId, passage);
      }
      if (!addedContainment.has(passageId)) {
        edges.push({
          edge_id: `view_contains:${passageId}`,
          source: edge.source,
          target: passageId,
          relation: "contains",
          provenance: { paper_id: edge.source, passage_id: provenance.passage_id, evidence_id: evidenceId, locator: provenance.locator || "" },
          confidence: 1,
          verified: false,
        });
        addedContainment.add(passageId);
      }
      edges.push({ ...edge, source: passageId });
    } else {
      edges.push(edge);
    }
  }
  return { ...graph, nodes, edges, unlocatedEdges };
}

function layoutGraph(graph) {
  const positions = new Map();
  const mainTypes = ["paper", "passage", "claim"].filter(type => graph.nodes.some(node => node.node_type === type));
  const maxColumn = Math.max(1, ...mainTypes.map(type => graph.nodes.filter(node => node.node_type === type).length));
  const mainHeight = Math.max(440, 100 + maxColumn * 104);
  const findings = graph.nodes.filter(node => node.node_type === "finding");
  const other = graph.nodes.filter(node => ![...mainTypes, "finding"].includes(node.node_type));
  const extra = [...findings, ...other];
  const extraRows = Math.ceil(extra.length / 2);
  const height = mainTypes.length ? mainHeight + (extraRows ? 70 + extraRows * 105 : 0) : Math.max(440, 100 + extraRows * 105);
  const xColumns = mainTypes.length === 3 ? [105, 365, 650]
    : mainTypes.length === 2 ? [215, 545] : [380];
  mainTypes.forEach((type, column) => {
    const members = graph.nodes.filter(node => node.node_type === type);
    const firstY = (mainHeight - (members.length - 1) * 104) / 2;
    members.forEach((node, index) => positions.set(node.node_id, {
      x: xColumns[column], y: firstY + index * 104, width: CARD_WIDTH[type] || 180,
    }));
  });
  extra.forEach((node, index) => positions.set(node.node_id, {
    x: extra.length === 1 ? 380 : index % 2 ? 540 : 220,
    y: (mainTypes.length ? mainHeight + 115 : 130) + Math.floor(index / 2) * 105,
    width: CARD_WIDTH[node.node_type] || 180,
  }));
  return { positions, height };
}

function addText(parent, value, className, x, y, anchor = "start") {
  const text = el("text", { x, y, "text-anchor": anchor, class: className });
  text.textContent = value;
  parent.append(text);
  return text;
}

function short(value, length = 26) {
  const text = String(value || "");
  return text.length > length ? `${text.slice(0, length - 1)}…` : text;
}

function detailLine(detail, label, value) {
  if (value === undefined || value === null || value === "" || (Array.isArray(value) && !value.length)) return;
  const row = document.createElement("div");
  row.className = "galaxy-detail-row";
  const name = document.createElement("span");
  name.textContent = label;
  const content = document.createElement("p");
  content.textContent = Array.isArray(value) ? value.join("、") : String(value);
  row.append(name, content);
  detail.append(row);
}

function detailHeading(detail, heading, badge) {
  detail.replaceChildren();
  const title = document.createElement("h3");
  title.textContent = heading;
  detail.append(title);
  if (badge) {
    const chip = document.createElement("span");
    chip.className = "galaxy-detail-badge";
    chip.textContent = badge;
    detail.append(chip);
  }
  detail.scrollTop = 0;
}

function showNode(detail, node) {
  const meta = node.metadata || {};
  detailHeading(detail, TYPE_LABEL[node.node_type] || node.node_type, STATUS_LABEL[node.status] || node.status);
  detailLine(detail, "完整内容", node.label);
  detailLine(detail, "节点 ID", node.node_id);
  if (node.node_type === "passage") {
    detailLine(detail, "精确位置", meta.locator);
    detailLine(detail, "证据 ID", meta.evidence_id);
    detailLine(detail, "所属论文", meta.paper_id);
    detailLine(detail, "段落置信度（非结论正确率）", meta.span_confidence);
  } else if (node.node_type === "paper") {
    detailLine(detail, "年份与来源", [meta.year, meta.source].filter(Boolean).join(" · "));
  } else if (node.node_type === "claim") {
    detailLine(detail, "适用范围", meta.scope);
    detailLine(detail, "结论置信度", meta.confidence);
  } else if (node.node_type === "hypothesis") {
    detailLine(detail, "研究缺口", meta.gap);
    detailLine(detail, "新颖性风险", meta.novelty_risk);
    detailLine(detail, "可证伪条件", meta.falsification);
    detailLine(detail, "最小实验", meta.minimal_experiment);
  } else if (node.node_type === "finding") {
    detailLine(detail, "问题说明", meta.description);
    detailLine(detail, "原始依据", meta.evidence);
    detailLine(detail, "受影响 Claim ID", meta.affected_claims);
    detailLine(detail, "最小补实验", meta.recommendation);
    if (!meta.affected_claims?.length) detailLine(detail, "关系说明", "没有可核验的 Claim ID，因此未绘制影响结论的连线。");
  }
  detailLine(detail, "来源地址", meta.source_url);
  if (meta.synthetic) detailLine(detail, "材料性质", "教学合成材料，不是公开论文实验结果。");
}

function showEdge(detail, edge, nodeById) {
  const provenance = edge.provenance || {};
  const source = nodeById.get(edge.source);
  const target = nodeById.get(edge.target);
  detailHeading(detail, RELATION_LABEL[edge.relation] || edge.relation, edge.verified ? "有核验记录" : "未标记核验");
  detailLine(detail, "关系路径", `${source?.node_id || edge.source} → ${target?.node_id || edge.target}`);
  if (EVIDENCE_RELATIONS.has(edge.relation)) {
    detailLine(detail, "对应结论", target?.label);
    detailLine(detail, "原文段落", provenance.passage || source?.label);
    detailLine(detail, "精确位置", provenance.locator || source?.metadata?.locator);
    detailLine(detail, "段落置信度（非结论正确率）", Number(edge.confidence).toFixed(2));
    detailLine(detail, "证据 ID", provenance.evidence_id || source?.metadata?.evidence_id);
    detailLine(detail, "所属论文", provenance.paper_id || source?.metadata?.paper_id);
    detailLine(detail, "建立者 / 核验者", `${provenance.created_by || "—"} / ${provenance.verified_by || "—"}`);
  } else if (edge.relation === "contains") {
    detailLine(detail, "说明", "这只表示论文收录了该段落，并不表示论文整体支持某个结论。");
    detailLine(detail, "段落原文", target?.label);
    detailLine(detail, "精确位置", provenance.locator);
  } else {
    detailLine(detail, "说明", edge.relation === "motivates" ? "该结论为假设提供研究动机，不等同于已验证假设。" : "仅展示后台记录的明确关系。");
    detailLine(detail, "关系出处", Object.entries(provenance).map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(", ") : value}`).join(" · "));
  }
}

function addMarkers(svg) {
  const defs = el("defs");
  for (const [relation, color] of [["supports", "#55e6ae"], ["contradicts", "#ff6f91"], ["insufficient", "#8291ae"], ["motivates", "#ffd166"], ["affects", "#ff6f91"], ["other", "#718bff"]]) {
    const marker = el("marker", { id: `galaxy-arrow-${relation}`, viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 6, markerHeight: 6, orient: "auto" });
    marker.append(el("path", { d: "M 0 0 L 10 5 L 0 10 z", fill: color }));
    defs.append(marker);
  }
  svg.append(defs);
}

function edgePath(from, to, edge) {
  if (edge.relation === "affects" && from.y > to.y + 65) {
    const x1 = from.x, y1 = from.y - 37, x2 = to.x, y2 = to.y + 37;
    return `M ${x1} ${y1} C ${x1} ${(y1 + y2) / 2} ${x2} ${(y1 + y2) / 2} ${x2} ${y2}`;
  }
  const forward = to.x >= from.x;
  const x1 = from.x + (forward ? from.width / 2 : -from.width / 2);
  const x2 = to.x + (forward ? -to.width / 2 : to.width / 2);
  const mid = (x1 + x2) / 2;
  return `M ${x1} ${from.y} C ${mid} ${from.y} ${mid} ${to.y} ${x2} ${to.y}`;
}

function cardText(node) {
  const meta = node.metadata || {};
  if (node.node_type === "passage") return [short(meta.locator || meta.evidence_id, 26), short(node.label, 28)];
  if (node.node_type === "paper") return [short(node.label, 25), short([meta.year, meta.source].filter(Boolean).join(" · "), 29)];
  if (node.node_type === "finding") return [short(node.label, 28), short(meta.description, 31)];
  return [short(node.label, 29), node.node_type === "claim" ? short(meta.scope, 30) : short(meta.gap, 30)];
}

export function renderGalaxy(svg, rawGraph, detail, summary) {
  const graph = normalizeGraph(rawGraph);
  const nodeById = new Map(graph.nodes.map(node => [node.node_id, node]));
  const { positions, height } = layoutGraph(graph);
  svg.replaceChildren();
  svg.setAttribute("viewBox", `0 0 760 ${height}`);
  addMarkers(svg);

  const edgeElements = new Map();
  const edgeById = new Map(graph.edges.map(edge => [edge.edge_id, edge]));
  const nodeElements = new Map();
  function focus(ids) {
    const related = new Set(ids);
    for (let pass = 0; pass < 2; pass++) {
      for (const edge of graph.edges) {
        if (related.has(edge.source) && edge.relation === "contains") related.add(edge.target);
        if (related.has(edge.target) && edge.relation === "contains") related.add(edge.source);
        if (related.has(edge.source) && EVIDENCE_RELATIONS.has(edge.relation)) related.add(edge.target);
        if (related.has(edge.target) && EVIDENCE_RELATIONS.has(edge.relation)) related.add(edge.source);
      }
    }
    for (const [id, element] of nodeElements) element.classList.toggle("dimmed", !related.has(id));
    for (const [id, element] of edgeElements) {
      const edge = edgeById.get(id);
      element.classList.toggle("dimmed", !related.has(edge.source) || !related.has(edge.target));
    }
  }

  for (const edge of graph.edges) {
    const from = positions.get(edge.source), to = positions.get(edge.target);
    if (!from || !to) continue;
    const group = el("g", { class: `galaxy-edge relation-${edge.relation}`, "data-edge-id": edge.edge_id, role: "button", tabindex: 0, "aria-label": `${RELATION_LABEL[edge.relation] || edge.relation}: ${edge.source} 到 ${edge.target}` });
    const path = edgePath(from, to, edge);
    group.append(el("path", { d: path, class: "galaxy-edge-hit" }));
    group.append(el("path", { d: path, class: "galaxy-edge-line", "marker-end": edge.relation === "contains" ? "" : `url(#galaxy-arrow-${["supports", "contradicts", "insufficient", "motivates", "affects"].includes(edge.relation) ? edge.relation : "other"})` }));
    if (EVIDENCE_RELATIONS.has(edge.relation)) {
      const captionX = (from.x + to.x) / 2, captionY = (from.y + to.y) / 2 - 8;
      group.append(el("rect", { x: captionX - 34, y: captionY - 13, width: 68, height: 19, rx: 6, class: "galaxy-edge-badge" }));
      addText(group, RELATION_LABEL[edge.relation], "galaxy-edge-caption", captionX, captionY + 1, "middle");
    }
    const title = el("title");
    title.textContent = `${RELATION_LABEL[edge.relation] || edge.relation} · ${edge.source} → ${edge.target}`;
    group.append(title);
    const select = () => { focus([edge.source, edge.target]); showEdge(detail, edge, nodeById); };
    group.addEventListener("click", select);
    group.addEventListener("keydown", event => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); select(); } });
    edgeElements.set(edge.edge_id, group);
    svg.append(group);
  }

  for (const node of graph.nodes) {
    const position = positions.get(node.node_id);
    if (!position) continue;
    const synthetic = node.status === "synthetic" || node.metadata?.synthetic;
    const group = el("g", { class: `galaxy-node type-${node.node_type} status-${node.status}${synthetic ? " synthetic" : ""}`, transform: `translate(${position.x} ${position.y})`, "data-node-id": node.node_id, role: "button", tabindex: 0, "aria-label": `${TYPE_LABEL[node.node_type] || node.node_type}: ${node.label}` });
    group.append(el("rect", { x: -position.width / 2, y: -36, width: position.width, height: 72, rx: 12, class: "galaxy-card" }));
    addText(group, TYPE_LABEL[node.node_type] || node.node_type, "galaxy-card-type", -position.width / 2 + 12, -17);
    addText(group, STATUS_LABEL[node.status] || node.status || "", "galaxy-card-status", position.width / 2 - 12, -17, "end");
    const [headline, subline] = cardText(node);
    addText(group, headline, "galaxy-card-headline", -position.width / 2 + 12, 6);
    addText(group, subline, "galaxy-card-subline", -position.width / 2 + 12, 24);
    const title = el("title");
    title.textContent = node.label;
    group.append(title);
    const select = () => { focus([node.node_id]); showNode(detail, node); };
    group.addEventListener("click", select);
    group.addEventListener("keydown", event => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); select(); } });
    nodeElements.set(node.node_id, group);
    svg.append(group);
  }

  const count = relation => graph.edges.filter(edge => edge.relation === relation).length;
  const syntheticCount = graph.nodes.filter(node => node.node_type === "paper" && (node.status === "synthetic" || node.metadata?.synthetic)).length;
  const findingCount = graph.nodes.filter(node => node.node_type === "finding").length;
  const hypothesisCount = graph.nodes.filter(node => node.node_type === "hypothesis").length;
  const part = `${count("supports")} 支持 · ${count("contradicts")} 反证 · ${count("insufficient")} 证据不足`;
  summary.textContent = (findingCount && !graph.nodes.some(node => node.node_type === "claim")
    ? `${findingCount} 项实验问题 · 无明确 Claim ID 关联，不绘制推测关系。点击问题查看原始依据。`
    : `${graph.nodes.filter(node => node.node_type === "passage").length} 个精确段落 · ${part}${hypothesisCount ? ` · ${hypothesisCount} 个假设 / ${count("motivates")} 条启发关系` : ""}${syntheticCount ? ` · ${syntheticCount} 篇教学合成论文` : ""}。点击卡片或关系查看出处。`)
    + (graph.unlocatedEdges ? ` ${graph.unlocatedEdges} 条旧关系缺少段落原文或位置，未绘制。` : "");
  detailHeading(detail, "证据详情", "选择图中对象");
  detailLine(detail, "阅读方式", "论文收录具体段落；只有段落到结论的有色箭头才表达支持、反证或证据不足。点击后会突出对应路径。");
  svg.setAttribute("aria-label", `证据图：${graph.nodes.length} 个节点，${graph.edges.length} 条有出处的关系`);
}
