export function appendEvent(container, event) {
  container.querySelector(".empty")?.remove();
  const row=document.createElement("div"); row.className=`event ${event.event_type.includes("challenge")?"challenge":""}`;
  const time=new Date(event.created_at).toLocaleTimeString([], {hour12:false});
  const decision=event.event_type==="collaboration_decision"
    ? `Reviewer ${event.payload.activate?"JOIN":"SKIP"} · risk ${Number(event.payload.risk_score).toFixed(2)} · ${event.payload.reason}`
    : null;
  const lifecycle=event.event_type==="agent_left" && event.payload?.status==="completed"
    ? "完成职责 · 已离队"
    : event.event_type==="agent_joined" ? "加入运行团队" : null;
  const summary=decision || lifecycle || event.payload?.summary || event.payload?.title || event.payload?.tool_name || event.event_type.replaceAll("_"," ");
  const stamp=document.createElement("time");stamp.textContent=time;
  const agent=document.createElement("b");agent.textContent=event.agent||"system";
  const detail=document.createElement("span");detail.textContent=summary;
  row.append(stamp,agent,detail);
  container.append(row);
  // Wait for layout so the final event is fully visible inside the scroll pane.
  requestAnimationFrame(() => { container.scrollTop = container.scrollHeight; });
}
export function renderDag(svg, nodes) {
  const NS="http://www.w3.org/2000/svg"; const values=[...nodes.values()]; svg.replaceChildren();
  const pos=new Map(values.map((n,i)=>[n.id,{x:55+(i%4)*135,y:55+Math.floor(i/4)*110}]));
  values.forEach(n=>n.dependencies.forEach(dep=>{if(pos.has(dep)){const a=pos.get(dep),b=pos.get(n.id),line=document.createElementNS(NS,"line"); for(const [k,v] of Object.entries({x1:a.x,y1:a.y,x2:b.x,y2:b.y,class:"edge"}))line.setAttribute(k,v); svg.append(line);}}));
  values.forEach(n=>{const p=pos.get(n.id),g=document.createElementNS(NS,"g");g.setAttribute("transform",`translate(${p.x} ${p.y})`);const rect=document.createElementNS(NS,"rect");for(const[k,v]of Object.entries({x:-48,y:-23,width:96,height:46,rx:10,fill:"#0a1223",stroke:n.status==="completed"?"#55e6ae":n.status==="skipped"?"#77839c":"#55d8ff"}))rect.setAttribute(k,v);g.append(rect);const t=document.createElementNS(NS,"text");t.setAttribute("text-anchor","middle");t.setAttribute("y",4);t.setAttribute("class","node-label");t.textContent=n.id;g.append(t);svg.append(g);});
}
