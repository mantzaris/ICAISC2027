"use strict";
const $=id=>document.getElementById(id), ns="http://www.w3.org/2000/svg";
const colors={source:"#31839b",observation:"#97b5c5",report:"#c08a37",annotation:"#7760a5",action:"#468266"};
let state=null,selected=null,busy=false,domainInitialized=false;
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n};
const svg=(tag,attrs)=>{const n=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,v));return n};
const fmt=x=>Number(x).toFixed(4);
async function api(path,payload){if(busy)return;busy=true;$("error").hidden=true;try{const response=await fetch(path,payload===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});const data=await response.json();if(!response.ok)throw Error(data.error||"The controller rejected this request.");state=data;render();}catch(error){$("error").textContent=error.message;$("error").hidden=false;}finally{busy=false;}}
function choose(id){selected=id;renderGraph();renderDetails();}
function label(node){if(node.kind==="source")return "Source "+"ABCD"[node.source];if(node.kind==="observation")return "ABCD"[node.source]+" = "+node.value;return node.label.replaceAll("_"," ");}
function renderGraph(){const root=$("graph");root.replaceChildren();const nodes=state.graph.nodes,byId=new Map(nodes.map(n=>[n.id,n]));const xy=n=>[70+(n.x+3)/6*710,45+(n.y+3)/6*395];for(const edge of state.graph.edges){if(edge.type==="two_step"&&!$("two-step").checked)continue;const a=byId.get(edge.source),b=byId.get(edge.target);if(!a||!b)continue;const [x1,y1]=xy(a),[x2,y2]=xy(b);const line=svg("line",{x1,y1,x2,y2,class:"graph-edge "+edge.type+([edge.source,edge.target].includes(selected)?" focus":"")});const title=svg("title",{});title.textContent=edge.type+" · weight "+edge.weight;line.append(title);root.append(line);}for(const node of nodes){const [x,y]=xy(node),group=svg("g",{transform:`translate(${x},${y})`,class:"graph-node"+(node.id===selected?" selected":""),tabindex:0,role:"button","aria-label":label(node)});group.append(svg("circle",{r:node.kind==="observation"?9:15,fill:colors[node.kind],stroke:"white","stroke-width":2}));const text=svg("text",{x:0,y:node.kind==="observation"?23:30,"text-anchor":"middle"});text.textContent=label(node);group.append(text);group.onclick=()=>choose(node.id);group.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();choose(node.id);}};root.append(group);}const list=$("node-list");list.replaceChildren();for(const node of nodes){const button=el("button",label(node));button.onclick=()=>choose(node.id);button.setAttribute("aria-pressed",node.id===selected);list.append(button);}$("graph-caption").textContent=`${nodes.length} nodes · ${state.graph.edges.length} typed links · layout computed on CUDA`;}
function renderDetails(){
  const box=$("details");box.replaceChildren();
  const node=state.graph.nodes.find(n=>n.id===selected);
  if(!node){box.textContent="Select a node in the network or list.";return;}
  box.append(el("strong",label(node)),el("p",node.kind+" · "+node.id));
  if(node.kind==="report"){$("report").value=node.report_id;showReport();box.append(el("p","This report is open in the annotation panel."));}
  if(node.quote)box.append(el("p",'“'+node.quote+'”'));
  if(node.confidence!==undefined)box.append(el("p","Initial support: "+node.confidence));
  if(node.source!==undefined){
    const observed=state.observations.filter(o=>o.source===node.source).slice(-3);
    for(const o of observed)box.append(el("p","Value "+(o.value===null?"missing":o.value)+" · acquired "+o.acquired+" · arrived "+o.arrival));
  }
  const option=state.options.find(o=>o.id===(node.kind==="action"?node.action:node.kind==="source"?node.source:-2));
  if(option){
    box.append(el("p",option.why.join("; ")));
    const button=el("button","Collect "+option.source,"small");
    button.disabled=!option.feasible||state.finished;
    button.onclick=()=>api("/api/step",{choice:option.id});box.append(button);
  }
  const links=state.graph.edges.filter(e=>e.source===node.id||e.target===node.id),ul=el("ul");
  for(const link of links){
    const other=link.source===node.id?link.target:link.source;
    const item=el("li",link.type.replaceAll("_"," ")+" → ");
    const button=el("button",other,"small");button.onclick=()=>choose(other);
    item.append(button);ul.append(item);
  }
  box.append(ul);
}
function edgeKind(edge){return ["observed","two_step"].includes(edge.type)?"undirected":"directed";}
function showReport(){const report=state.reports.find(r=>r.id===$("report").value);$("report-text").textContent=report?.text||"No report is available at this step.";$("report-meta").textContent=report?`Provider ${report.group} · available step ${report.arrival} · expires step ${report.expires}${report.expires<=state.epoch?' · Expired: inspection only':''}`:"";}
function render(){const s=state;renderDomain(s);configureAnnotations(s);$("mode").textContent=s.mode;$("clock").textContent=s.finished?"Complete":`${s.epoch} / ${s.deadline}`;$("probability").textContent=(100*s.current_target_probability).toFixed(1)+"%";$("resources").textContent=s.remaining.map(x=>Number(x).toFixed(0)).join(" / ");$("window").textContent=s.graph.window?`${s.graph.window} steps`:"No observations";$("pending").textContent=s.pending.length;const oldReport=$("report").value;$("report").replaceChildren(...s.reports.map(r=>{const option=el("option",r.id+" · "+r.group);option.value=r.id;return option;}));if(s.reports.some(r=>r.id===oldReport))$("report").value=oldReport;else if(s.reports.length)$("report").value=s.reports.at(-1).id;showReport();renderGraph();renderDetails();$("staged").textContent=s.staged?"Preview staged: "+s.staged.reason.replaceAll("_"," ")+". Commit it with the next collection or wait.":"";const body=$("options");body.replaceChildren();for(const option of s.options){const row=el("tr",undefined,option.feasible?(option.id===s.recommended?"recommended":""):"infeasible"),name=el("td");name.append(el("strong",option.source+" · arrives "+option.arrival));if(option.id===s.recommended)name.firstChild.append(el("span","recommended","badge"));name.append(el("small",option.description));row.append(name,el("td",fmt(option.gain)),el("td",fmt(option.verification)),el("td",fmt(option.before_score)+" → "+fmt(option.score)),el("td",option.cost.join(" / ")),el("td",option.why.join("; ")));const cell=el("td"),button=el("button","Collect "+option.source);button.disabled=!option.feasible||s.finished;button.onclick=()=>api("/api/step",{choice:option.id});cell.append(button);row.append(cell);body.append(row);}$("recommended").disabled=s.finished||s.recommended<0;$("wait").disabled=s.finished;const ledger=$("ledger");ledger.replaceChildren();for(const r of s.ledger){const item=el("article");item.append(el("small","STEP "+r.epoch),el("strong",r.action<0?"Wait":"Collect "+"ABCD"[r.action]),el("small",r.human_override===null?"Controller selected":"Operator selected"));if(r.intervention?.accepted)item.append(el("small",r.intervention.reason.replaceAll("_"," ")));ledger.append(item);}if(!s.ledger.length)ledger.textContent="No collection decisions yet.";}
$("two-step").onchange=renderGraph;$("report").onchange=showReport;$("confidence").oninput=()=>$("confidence-value").value=Number($("confidence").value).toFixed(2);$("use-selection").onclick=()=>{const text=window.getSelection().toString();if(text&&$("report-text").textContent.includes(text))$("quote").value=text.slice(0,state.annotation_max_length||180);};$("annotation-form").onsubmit=e=>{e.preventDefault();api("/api/annotate",{report_id:$("report").value,predicate:$("predicate").value,quote:$("quote").value,confidence:Number($("confidence").value),onset:Number($("onset").value),select:-1,reason:"Operator annotation from cited report passage."});};$("discard").onclick=()=>api("/api/discard",{});$("wait").onclick=()=>api("/api/step",{choice:-1});$("recommended").onclick=()=>api("/api/step",{});$("reset").onclick=()=>{selected=null;$("quote").value="";api("/api/reset",{regime:$("regime").value,condition:$("condition").value,domain:$("domain").value,native_id:$("native-case").value||null});};
$("export").onclick=()=>{
  if(!state)return;
  const escape=s=>String(s).replace(/[<>&"']/g,c=>({"<":"&lt;",">":"&gt;","&":"&amp;",'"':"&quot;","'":"&apos;"}[c]));
  const fields={kind:"string",source:"integer",action:"integer",report_id:"string",group:"string",
    quote:"string",confidence:"double",expires:"integer",score:"double",feasible:"boolean",
    document_sha256:"string",predicate:"string"};
  const definitions=Object.entries(fields).map(([key,type])=>`<attribute id="${key}" title="${key}" type="${type}"/>`).join("");
  const nodes=state.graph.nodes.map(n=>{
    const claim=n.kind==="annotation"?state.knowledge.find(k=>k.group===n.group):null;
    const values={...claim,...n};
    const attributes=Object.keys(fields).filter(key=>values[key]!==undefined)
      .map(key=>`<attvalue for="${key}" value="${escape(values[key])}"/>`).join("");
    return `<node id="${escape(n.id)}" label="${escape(label(n))}"><attvalues>${attributes}</attvalues><viz:position x="${n.x}" y="${n.y}" z="0"/></node>`;
  }).join("");
  const edges=state.graph.edges.map((e,i)=>`<edge id="${i}" source="${escape(e.source)}" target="${escape(e.target)}" label="${e.type}" type="${edgeKind(e)}" weight="${e.weight}"><attvalues><attvalue for="relationship" value="${e.type}"/></attvalues></edge>`).join("");
  const xml=`<?xml version="1.0" encoding="UTF-8"?><gexf xmlns="http://www.gexf.net/1.2draft" xmlns:viz="http://www.gexf.net/1.2draft/viz" version="1.2"><meta><description>Typed evidence relationships; associations are not causal links. Epoch ${state.epoch}; verification weight ${state.score_weight}.</description></meta><graph defaultedgetype="directed"><attributes class="node">${definitions}</attributes><attributes class="edge"><attribute id="relationship" title="relationship" type="string"/></attributes><nodes>${nodes}</nodes><edges>${edges}</edges></graph></gexf>`;
  const url=URL.createObjectURL(new Blob([xml],{type:"application/xml"})),a=el("a");
  a.href=url;a.download="collection-step-"+state.epoch+".gexf";a.click();URL.revokeObjectURL(url);
};
function renderDomain(s){
  if(!domainInitialized){
    domainInitialized=true;$("domain").value=s.domain;
    selectDomain().then(()=>{if(s.domain==="real")$("native-case").value=s.scenario_id;});
  }
  $("scenario-description").textContent=s.scenario_description+" · Verification weight "+s.score_weight;
  const entries=s.annotation_choices||(s.domain==="real"?[
    ["high_flow","Future downstream high flow"],["low_flow","Future downstream low flow"],
    ["abstain","Retract this report’s annotation"]
  ]:[
    ["shared_AB","A and B share a polarity fault"],["fault_A","A has a polarity fault"],
    ["fault_B","B has a polarity fault"],["world_change","The process genuinely changed"],
    ["nominal","No exceptional mechanism"],["abstain","Retract this report’s annotation"]
  ]);
  const choiceKey=s.domain+":"+(s.method_version||"original");
  if($("predicate").dataset.domain!==choiceKey){
    $("predicate").replaceChildren(...entries.map(([value,text])=>{const option=el("option",text);option.value=value;return option;}));
    $("predicate").dataset.domain=choiceKey;
  }
}
function configureAnnotations(s){
  const followup=s.method_version==="followup_ipv";
  const max=s.annotation_max_length||180;
  $("quote").maxLength=max;$("quote-limit").textContent=`(up to ${max} characters)`;
  if($("confidence").dataset.version!==String(followup)){
    Object.assign($("confidence"),followup?{min:".65",max:".80",step:".15",value:".80"}:{min:".05",max:".95",step:".05",value:".70"});
    $("confidence").dataset.version=String(followup);
    $("confidence-value").value=Number($("confidence").value).toFixed(2);
  }
  $("support-hint").textContent=followup?"Choose moderate (0.65) or strong (0.80) support. Your attestation supplies the semantic check in this demonstration; the cited claim may still be false.":"A report claim can be plausible before it is confirmed. Confidence above 0.5 supports it; below 0.5 opposes it.";
  $("onset-field").hidden=!followup||s.domain!=="synthetic"||["nominal","abstain"].includes($("predicate").value);
}
$("predicate").onchange=()=>{if(state)configureAnnotations(state);};
async function selectDomain(){
  const native=$("domain").value==="real";
  $("regime").hidden=native;$("condition").hidden=native;$("native-case").hidden=!native;
  if(native&&!$("native-case").options.length){
    try{
      const response=await fetch("/api/scenarios"),rows=await response.json();
      if(!response.ok)throw Error(rows.error||"Native scenarios could not be loaded.");
      $("native-case").replaceChildren(...rows.map(row=>{const option=el("option",row.label);option.value=row.id;return option;}));
    }catch(error){$("error").textContent=error.message;$("error").hidden=false;}
  }
}
$("domain").onchange=selectDomain;
api("/api/state");
