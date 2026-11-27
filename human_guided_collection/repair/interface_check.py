"""Scripted browser check through the live GPU workbench's SSH tunnel."""
import base64
import datetime as dt
import hashlib
import json
from pathlib import Path
import time
import xml.etree.ElementTree as ET
import requests
import websocket

ROOT=Path(__file__).resolve().parents[1]
BASE="http://127.0.0.1:18780";DEBUG="http://127.0.0.1:9230"
target=requests.put(DEBUG+"/json/new?"+BASE,timeout=10).json()
connection=websocket.create_connection(target["webSocketDebuggerUrl"],origin=DEBUG,timeout=30)
counter=0;events=[];checks=[]

def call(method,params=None):
    global counter
    counter+=1;identity=counter;connection.send(json.dumps(dict(id=identity,method=method,params=params or {})))
    while True:
        message=json.loads(connection.recv())
        if message.get("id")==identity:
            if "error" in message:raise RuntimeError(message["error"])
            return message.get("result",{})
        events.append(message)

def evaluate(expression):
    result=call("Runtime.evaluate",dict(expression=expression,returnByValue=True,awaitPromise=True))
    if "exceptionDetails" in result:raise RuntimeError(result["exceptionDetails"])
    return result["result"].get("value")

def wait(expression):
    for _ in range(200):
        if evaluate(expression):return
        time.sleep(.05)
    raise TimeoutError(expression)

def post(path,payload):
    return requests.post(BASE+"/api/"+path,json=payload,timeout=20)

call("Runtime.enable");call("Log.enable")
call("Emulation.setDeviceMetricsOverride",dict(width=1500,height=1250,deviceScaleFactor=1,mobile=False))
wait("typeof state!=='undefined' && state!==null")
evaluate("call('reset',{domain:'synthetic',index:0})")
assert evaluate("state.ticks===0 && state.graph.nodes.length===36 && state.reports.every(r=>!('text' in r))")
assert evaluate("document.querySelectorAll('#options .option').length===6")
checks.append("36-node network and six scored actions; unread text withheld")
initial=evaluate("state")
assert "truth" not in json.dumps(initial) and "faithful_to_structure" not in json.dumps(initial)
checks.append("public export excludes target, actual structure and unread responses")
evaluate("document.querySelector('[data-action=\"5\"]').click()")
wait("state.pending_topic===1 && !document.body.classList.contains('busy')")
assert evaluate("state.ticks===1 && state.reviews===1 && state.reports[1].read && !state.reports[0].read")
checks.append("opening a review consumes one tick and reveals only its report")
assert post("request",dict(action=0)).status_code==400
assert post("annotate",dict(operation="complement_bits",quote="fabricated")).status_code==400
assert post("annotate",dict(operation="copy_A",quote=evaluate("state.reports[1].text"))).status_code==400
checks.append("pending review, fabricated citation and wrong-topic edit rejected without mutation")
evaluate("document.getElementById('operation').value=state.reports[1].text.includes('reverses')?'complement_bits':'preserve_bits';document.getElementById('preview').click()")
wait("state.staged!==null && !document.body.classList.contains('busy')")
assert evaluate("Math.abs(state.probability-state.before_probability)<1e-12 && state.options.some(o=>Math.abs(o.loss-o.before_loss)>1e-8)")
assert evaluate("state.graph.nodes.some(n=>n.id==='claim_preview') && state.graph.edges.some(e=>e.type==='preview_edit')")
checks.append("structural preview changes continuation values despite unchanged target probability")
preview=evaluate("state")
evaluate("document.getElementById('discard').click()")
wait("state.staged===null && !document.body.classList.contains('busy')")
assert evaluate("state.ticks===1 && state.pending_topic===1 && !state.graph.nodes.some(n=>n.id==='claim_preview')")
checks.append("discard keeps the charged review but removes staged evidence")
evaluate("document.getElementById('operation').value=state.reports[1].text.includes('reverses')?'complement_bits':'preserve_bits';document.getElementById('preview').click()")
wait("state.staged!==null && !document.body.classList.contains('busy')")
evaluate("select('claim_preview');document.getElementById('listTab').click()")
assert evaluate("document.querySelectorAll('#nodeList tr.selected').length===1 && document.getElementById('selected').textContent.includes('Preview')")
evaluate("document.querySelector('#nodeList tr').click();document.getElementById('graphTab').click()")
assert evaluate("document.querySelectorAll('#network .node.selected').length===1")
checks.append("network and list share selection and expose typed connections")
before=evaluate("state.probability")
# Layout is a client-only operation and cannot mutate inference.
evaluate("document.getElementById('network').scrollIntoView({block:'center'});window.dragEvents=[];for(const type of ['pointerdown','pointermove','pointerup'])document.getElementById('network').addEventListener(type,e=>window.dragEvents.push({type,target:e.target.tagName,node:e.target.closest('.node')?.dataset.node}),true)")
position=evaluate("(()=>{for(const n of document.querySelectorAll('#network .node')){const r=n.querySelector('circle').getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;if(document.elementFromPoint(x,y)?.closest('.node')===n){window.dragNode=n;return {x,y};}}return null;})()")
assert position is not None
transform=evaluate("window.dragNode.getAttribute('transform')")
call("Input.dispatchMouseEvent",dict(type="mouseMoved",**position))
call("Input.dispatchMouseEvent",dict(type="mousePressed",button="left",buttons=1,clickCount=1,**position))
call("Input.dispatchMouseEvent",dict(type="mouseMoved",buttons=1,x=position["x"]+70,y=position["y"]+20))
call("Input.dispatchMouseEvent",dict(type="mouseReleased",button="left",clickCount=1,x=position["x"]+70,y=position["y"]+20))
assert evaluate("window.dragNode.getAttribute('transform')")!=transform, evaluate("window.dragEvents")
assert evaluate("state.probability")==before
checks.append("layout changes leave the numerical forecast unchanged")
evaluate("renderGraph();select('claim_preview')")
evaluate("window.scrollTo(0,0)")
assert evaluate("document.documentElement.scrollWidth<=window.innerWidth")
call("Page.captureScreenshot",dict(format="png"))
shot=call("Page.captureScreenshot",dict(format="png",captureBeyondViewport=True,clip=dict(x=0,y=0,width=1500,height=1700,scale=1)))
(ROOT/".runtime/repair_interface_desktop.png").write_bytes(base64.b64decode(shot["data"]))
xml=requests.get(BASE+"/api/export.gexf",timeout=20).text;tree=ET.fromstring(xml);ns={"g":"http://www.gexf.net/1.2draft"}
nodes={n.get("id") for n in tree.findall(".//g:node",ns)}
assert len(nodes)>20 and all(e.get("source") in nodes and e.get("target") in nodes for e in tree.findall(".//g:edge",ns))
assert preview["staged"]["document_sha256"] in xml and "cites_exact_passage" in xml
checks.append("GEXF preserves exact citation hashes, typed links and complete endpoints")
evaluate("document.getElementById('commit').click()")
wait("state.pending_topic===null && state.ledger.length===1 && !document.body.classList.contains('busy')")
assert evaluate("state.ticks===1 && state.ledger[0].annotation.semantic_authority==='human_attestation'")
evaluate("document.querySelector('[data-action=\"1\"]').click()")
wait("state.ticks===2 && !document.body.classList.contains('busy')")
assert evaluate("state.observed[1]!==null && state.ledger.length===2")
assert post("request",dict(action=1)).status_code==400
checks.append("annotation commits once, collection reveals only requested feature, repeats rejected")
call("Emulation.setDeviceMetricsOverride",dict(width=390,height=844,deviceScaleFactor=1,mobile=True))
assert evaluate("document.documentElement.scrollWidth<=window.innerWidth")
checks.append("desktop and mobile layouts have no horizontal overflow")
evaluate("call('request',{action:0})")
evaluate("call('request',{action:2})")
assert evaluate("state.finished && state.ticks===4 && state.remaining_sensors===0")
assert post("request",dict(action=3)).status_code==400
checks.append("deadline and three-sensor budget enforced")
evaluate("call('reset',{domain:'semi_native',index:0})")
assert evaluate("state.context.includes('USGS') && state.context_count===67 && state.reports.every(r=>!r.read)")
evaluate("call('request',{action:4})")
evaluate("call('annotate',{operation:'abstain',quote:''})")
evaluate("call('commit',{})")
assert evaluate("state.ticks===1 && state.reviews===1 && state.ledger[0].result===2")
checks.append("67 native development contexts and charged abstention")
evaluate("call('request',{action:-1})")
assert evaluate("state.finished && state.ledger.at(-1).action===-1")
checks.append("operator may stop early with a recorded decision")
assert not any(e.get("method")=="Runtime.exceptionThrown" for e in events)
checks.append("no JavaScript exceptions")
sources=["repair/"+x for x in ("workbench.py","network.py","server.py","interface_check.py","interface/index.html","interface/style.css","interface/app.js")]
result=dict(checked_utc=dt.datetime.now(dt.timezone.utc).isoformat(),checks=checks,source_hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in sources},
    preview=preview,scope="Scripted development functionality; no participant or semantic-truth evaluation.")
result["pass"]=True;(ROOT/"repair/results").mkdir(exist_ok=True)
(ROOT/"repair/results/interface_validation.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(dict(checks=len(checks),passed=True)))
