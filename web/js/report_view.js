export function renderReport(container, report) {
  const claims=report.claims.map(c=>`<div class="claim"><code>${c.status}</code> ${c.text}<br><small>support=${c.supporting_evidence.join(", ")||"—"} · contradict=${c.contradicting_evidence.join(", ")||"—"}</small></div>`).join("");
  const findings=report.experiment_findings.map(f=>`<div class="finding"><code>${f.severity} · ${f.issue_code}</code><br>${f.description}<br>${f.recommendation}</div>`).join("");
  const ideas=report.hypotheses.map(h=>`<div class="claim"><code>${h.hypothesis_id} · ${h.status}</code> ${h.text}<br><small>Gap: ${h.research_gap}<br>Falsification: ${h.falsification_criterion}</small></div>`).join("");
  container.innerHTML=`<p>${report.summary}</p><h3>可信结论</h3>${report.trustworthy_conclusions.map(v=>`<div class="claim">${v}</div>`).join("")||"<p class=\"empty\">无无条件结论通过审计。</p>"}<h3>Claim–Evidence</h3>${claims||"<p class=\"empty\">本任务无 claim 输出。</p>"}<h3>实验诊断</h3>${findings||"<p class=\"empty\">本任务无实验诊断。</p>"}<h3>经审查假设</h3>${ideas||"<p class=\"empty\">本任务无假设输出。</p>"}<h3>必须后续动作</h3><ul>${report.required_followups.map(v=>`<li>${v}</li>`).join("")||"<li>人工复核后再用于科研决策。</li>"}</ul>`;
}

