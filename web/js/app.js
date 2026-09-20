import { api } from "./api.js";
import { state } from "./state.js?v=20260920-ui3";
import { renderTeam } from "./team_orbit.js?v=20260920-ui3";
import { renderGalaxy } from "./evidence_galaxy.js?v=20260920-galaxy6";
import { appendEvent, renderDag } from "./timeline.js?v=20260920-ui3";
import { renderEvolution } from "./evolution_tree.js";
import { renderReport } from "./report_view.js";
import { renderCompare } from "./compare_view.js";
import { installPageHorizontalScroll } from "./page_horizontal_scroll.js?v=20260920-scroll1";

const $=id=>document.getElementById(id); let socket;
function setTraceStatus(label, live=false){const chip=$("trace-status");chip.textContent=label;chip.classList.toggle("live",live);}
function showTeam(){renderTeam($("team-orbit"),state,$("team-summary"));}
const taskDescriptions={lit:"审计层级信用分配在 Semantic ID 推荐中的证据，并主动寻找反证。",experiment:"诊断 metrics、配置、日志与 manifest 中的泄漏、不公平比较和无效消融。",idea:"基于已有证据生成并审查可证伪的低成本研究假设。"};
$("task-kind").addEventListener("change",e=>{ $("objective").value=taskDescriptions[e.target.value]; if(e.target.value!=="lit") $("collaboration").value="auto"; $("collaboration").disabled=e.target.value!=="lit"; });

async function refreshEvolution(){try{const data=await api.evolution();$("production-badge").textContent=`POLICY ${data.production}`;renderEvolution($("evolution-tree"),data,$("evolution-detail"));}catch(e){$("system-status").textContent=`API ERROR · ${e.message}`;}}
$("refresh-evolution").addEventListener("click",refreshEvolution);

$("launch").addEventListener("click",async()=>{
  const button=$("launch");button.disabled=true;
  if(socket){socket.close();socket=null;}
  state.reset(null);showTeam();
  $("team-template").textContent="WAITING";
  $("system-status").textContent="MISSION · QUEUED";setTraceStatus("QUEUED");
  $("event-stream").innerHTML="<p class=\"empty\">等待第一条真实事件…</p>";
  $("evidence-galaxy").replaceChildren();$("galaxy-summary").textContent="正在等待本次任务的证据关系…";$("evidence-detail").textContent="任务完成后可点击段落、结论和关系查看出处。";
  for(const id of ["metric-score","metric-trust","metric-cost","metric-latency"])$(id).textContent="—";
  try{const started=await api.startDemo($("task-kind").value,$("policy").value,$("objective").value,$("collaboration").value);state.reset(started.run_id);$("run-id").textContent=started.run_id;connect(started.run_id);}catch(e){$("system-status").textContent=`FAILED · ${e.message}`;setTraceStatus("ERROR");button.disabled=false;}
});

function connect(runId){
  if(socket)socket.close();const proto=location.protocol==="https:"?"wss":"ws";socket=new WebSocket(`${proto}://${location.host}/ws/runs/${runId}`);
  socket.onmessage=async({data})=>{const event=JSON.parse(data);if(event.event_type==="stream_closed"){await complete(runId);return;}state.apply(event);appendEvent($("event-stream"),event);showTeam();renderDag($("research-dag"),state.nodes);if(event.event_type==="run_started"){$("team-template").textContent=event.payload.team_template;$("system-status").textContent="MISSION · RUNNING";setTraceStatus("LIVE",true);}if(event.event_type==="run_completed")setTraceStatus("FINALIZING");};
  socket.onerror=()=>{$("system-status").textContent="STREAM · ERROR";setTraceStatus("ERROR");};
}
async function complete(runId){try{const [run,graph,report,evaluation]=await Promise.all([api.run(runId),api.graph(runId),api.report(runId),api.evaluation(runId)]);renderGalaxy($("evidence-galaxy"),graph,$("evidence-detail"),$("galaxy-summary"));renderReport($("report-view"),report);$("metric-score").textContent=evaluation.primary_score.toFixed(3);$("metric-trust").textContent=((1-(evaluation.metrics.unsupported_claim_rate||evaluation.metrics.false_alarm_rate||0))*100).toFixed(0)+"%";$("metric-cost").textContent=run.cost_units.toFixed(2);$("metric-latency").textContent=run.latency_ms.toFixed(0)+"ms";$("system-status").textContent="MISSION · VERIFIED";setTraceStatus("COMPLETE");refreshEvolution();}catch(e){$("system-status").textContent=`MISSION · ERROR · ${e.message}`;setTraceStatus("ERROR");}finally{$("launch").disabled=false;}}
$("compare").addEventListener("click",async()=>{const button=$("compare");button.disabled=true;button.textContent="运行冻结 test…";try{renderCompare($("compare-view"),await api.compare());}catch(e){$("compare-view").style.display="block";$("compare-view").textContent=e.message;}finally{button.disabled=false;button.textContent="Baseline ↔ Evolved";}});
refreshEvolution();
showTeam();
installPageHorizontalScroll();
