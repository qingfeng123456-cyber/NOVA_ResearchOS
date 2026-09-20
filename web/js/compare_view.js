export function renderCompare(container, comparison) {
  const s=comparison.summary,w=comparison.win_tie_loss; container.style.display="block";
  container.innerHTML=`<h3>Frozen test · paired comparison</h3><div class="compare-grid"><div><small>MEAN DELTA</small><strong>${s.mean>=0?"+":""}${s.mean.toFixed(4)}</strong></div><div><small>95% BOOTSTRAP CI</small><strong>${s.low.toFixed(3)}…${s.high.toFixed(3)}</strong></div><div><small>WIN / TIE / LOSS</small><strong>${w.win} / ${w.tie} / ${w.loss}</strong></div></div>`;
}

