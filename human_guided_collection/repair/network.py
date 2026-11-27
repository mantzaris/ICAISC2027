"""Typed provenance/decision network with the inherited event-label overlay."""
import json
import xml.etree.ElementTree as ET
import torch
from study.common import tensor, digest
from study.graph import graph_from_history

COLORS = dict(source="#19799d", feature="#98c1d9", observation="#64a69a", event="#64a69a",
    report="#e2a53b", provider="#b5842e", annotation="#ca7949", edit="#be6658", model="#7e70a6",
    target="#566a97", action="#569083", resource="#89919c", tick="#acb3bd", decision="#477b79")


def build(state):
    nodes=[]; edges=[]
    def node(identity,kind,label,**kwargs): nodes.append(dict(id=identity,kind=kind,label=label,**kwargs))
    def edge(a,b,kind,weight=1.): edges.append(dict(source=a,target=b,type=kind,weight=weight))
    for i,name in enumerate("ABCD"):
        node("x"+name,"feature","Original "+name)
        node("s"+name,"source","Channel "+name,source=i)
        value=state["observed"][i]
        node("o"+name,"observation",name+" = "+("unread" if value is None else str(value)),value=value)
        edge("x"+name,"s"+name,"original_feature" if i!=1 else "candidate_input")
        edge("s"+name,"o"+name,"acquired" if value is not None else "not_acquired")
    node("route","edit","Route B")
    node("polarity","edit","Encode B")
    edge("xA","route","possible_copy");edge("xB","route","possible_own_feature")
    edge("route","polarity","then_encode");edge("polarity","sB","compiled_measurement")
    node("target","target",f"Target p = {state['probability']:.3f}")
    for m,p in enumerate(state["model_posterior"]):
        node("m"+str(m),"model",f"M{m}: {p:.2f}",posterior=p,alias=m//2,flip=m%2)
        edge("m"+str(m),"route","candidate_alias",p);edge("m"+str(m),"polarity","candidate_polarity",p)
        edge("m"+str(m),"target","mixture_component",p)
    for r in state["reports"]:
        node("provider"+r["id"],"provider",r["source"].replace("processing_",""))
        node(r["id"],"report",r["topic"].title()+" notice",report_id=r["id"],text=r.get("text"),read=r["read"])
        edge("provider"+r["id"],r["id"],"publishes")
        edge(r["id"],"route" if r["id"]=="r0" else "polarity","describes")
    for resource,label in (("energy","Energy / bandwidth"),("time","Four ticks"),("effort","Review effort")):
        node(resource,"resource",label)
    for tick in range(4):
        node("tick"+str(tick),"tick","Tick "+str(tick),elapsed=tick<state["ticks"])
        edge("tick"+str(tick),"time","consumes_tick")
    for option in state["options"]:
        a=option["id"];node("action"+str(a),"action",option["label"],action=a,feasible=option["feasible"],loss=option["loss"])
        edge("action"+str(a),"s"+"ABCD"[a] if a<4 else "r"+str(a-4),"requests")
        edge("action"+str(a),"time","costs_time")
        edge("action"+str(a),"energy" if a<4 else "effort","costs_resource")
    observations=[]
    if state.get("staged"):
        annotation=state["staged"]
        node("claim_preview","annotation","Preview: "+annotation["operation"],**annotation)
        edge(annotation["report_id"],"claim_preview","cites_exact_passage")
        edge("claim_preview","route" if state["pending_topic"]==0 else "polarity","preview_edit")
    for i,entry in enumerate(state["ledger"]):
        identity="decision"+str(i);node(identity,"decision",entry["label"],record=entry)
        edge(identity,"tick"+str(entry["tick"]),"recorded_at")
        if entry["action"]>=0: edge(identity,"action"+str(entry["action"]),"chose")
        if entry["action"] in range(4):
            observations.append(dict(source=entry["action"],value=entry["result"],acquired=entry["tick"],arrival=entry["tick"]+1))
        if entry.get("annotation"):
            claim="claim"+str(i);annotation=entry["annotation"]
            node(claim,"annotation",annotation["operation"],**annotation)
            edge(annotation["report_id"],claim,"cites_exact_passage")
            edge(claim,"route" if entry["action"]==4 else "polarity","supports_edit")
            edge(claim,identity,"applied_by")
    event=graph_from_history(observations,state["ticks"])
    for n in event["nodes"]:
        node(n["id"],"event",n["id"].replace("s", "Event "),value=n["value"])
        edge("s"+"ABCD"[n["source"]],n["id"],"event_label")
    edges.extend(event["edges"])
    index={n["id"]:i for i,n in enumerate(nodes)};n=len(nodes)
    adjacency=torch.zeros((n,n),device="cuda",dtype=torch.float64)
    for e in edges:
        a,b=index[e["source"]],index[e["target"]];adjacency[a,b]=adjacency[b,a]=max(.15,min(1.,abs(e["weight"])))
    centers=dict(feature=(-1.9,.5),source=(-1.,.3),observation=(-.3,-1.),event=(.2,-1.6),
        report=(1.2,1.),provider=(2.2,1.5),annotation=(.8,.5),edit=(-.1,.8),model=(.2,1.8),target=(-1.1,1.8),
        action=(-1.,-1.6),resource=(1.5,-1.7),tick=(2.4,-.6),decision=(1.2,-.5))
    anchors=tensor([[centers[x["kind"]][0]+.65*(int(digest(x["id"])[:4],16)/65535-.5),
                     centers[x["kind"]][1]+.9*(int(digest(x["id"])[4:8],16)/65535-.5)] for x in nodes])
    positions=anchors.clone()
    for _ in range(90):
        delta=positions[:,None,:]-positions[None,:,:];distance=delta.square().sum(-1).clamp_min(.025)
        force=(.009*delta/distance[:,:,None]-.004*adjacency[:,:,None]*delta).sum(1)
        positions=(positions+force+.07*(anchors-positions)).clamp(-3.5,3.5)
    for x,p in zip(nodes,positions.tolist()):x.update(x=p[0],y=p[1],color=COLORS[x["kind"]])
    return dict(nodes=nodes,edges=edges,layout_device="cuda",event_window=event["window"],
        event_window_scores=event["window_scores"],
        interpretation="Typed provenance and conditional model relations; spatial proximity and event associations are not causal evidence.")


def gexf(graph):
    ns="http://www.gexf.net/1.2draft";ET.register_namespace("",ns)
    viz="http://www.gexf.net/1.2draft/viz";ET.register_namespace("viz",viz)
    root=ET.Element("{"+ns+"}gexf",version="1.2");g=ET.SubElement(root,"{"+ns+"}graph",mode="static",defaultedgetype="directed")
    node_fields=("kind","report_id","operation","quote","document_sha256","posterior","feasible","action")
    for entity in ("node","edge"):
        attributes=ET.SubElement(g,"{"+ns+"}attributes",{"class":entity})
        ET.SubElement(attributes,"{"+ns+"}attribute",id="record",title="record",type="string")
        for field in (node_fields if entity=="node" else ("relationship",)):
            ET.SubElement(attributes,"{"+ns+"}attribute",id=field,title=field,type="string")
    nodes=ET.SubElement(g,"{"+ns+"}nodes")
    for n in graph["nodes"]:
        element=ET.SubElement(nodes,"{"+ns+"}node",id=n["id"],label=n["label"])
        values=ET.SubElement(element,"{"+ns+"}attvalues");ET.SubElement(values,"{"+ns+"}attvalue",{"for":"record","value":json.dumps(n,separators=(",",":"))})
        for field in node_fields:
            if field in n:ET.SubElement(values,"{"+ns+"}attvalue",{"for":field,"value":str(n[field])})
        ET.SubElement(element,"{"+viz+"}position",x=str(n["x"]),y=str(n["y"]),z="0")
        color=n["color"].lstrip("#")
        ET.SubElement(element,"{"+viz+"}color",r=str(int(color[:2],16)),g=str(int(color[2:4],16)),b=str(int(color[4:6],16)))
    edges=ET.SubElement(g,"{"+ns+"}edges")
    for i,e in enumerate(graph["edges"]):
        element=ET.SubElement(edges,"{"+ns+"}edge",id=str(i),source=e["source"],target=e["target"],label=e["type"],weight=str(e["weight"]))
        values=ET.SubElement(element,"{"+ns+"}attvalues");ET.SubElement(values,"{"+ns+"}attvalue",{"for":"record","value":json.dumps(e,separators=(",",":"))})
        ET.SubElement(values,"{"+ns+"}attvalue",{"for":"relationship","value":e["type"]})
    return ET.tostring(root,encoding="unicode",xml_declaration=True)
