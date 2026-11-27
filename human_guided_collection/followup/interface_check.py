"""Browser integration check against the live CUDA workbench through an SSH tunnel.

Requires an already-started Chromium debugging endpoint, requests and websocket-client.
This operates only on IPV follow-up development demonstration state.
"""
import base64
import datetime as dt
import json
from pathlib import Path
import time
import requests
import websocket

ROOT=Path(__file__).resolve().parents[1]
BASE="http://127.0.0.1:18779"
DEBUG="http://127.0.0.1:9229"
target=requests.put(DEBUG+"/json/new?"+BASE,timeout=10).json()
connection=websocket.create_connection(target["webSocketDebuggerUrl"],origin=DEBUG,timeout=30)
counter=0;events=[]
def call(method,params=None):
    global counter
    counter+=1;identity=counter
    connection.send(json.dumps({"id":identity,"method":method,"params":params or {}}))
    while True:
        message=json.loads(connection.recv())
        if message.get("id")==identity:
            if "error" in message:raise RuntimeError(message["error"])
            return message.get("result",{})
        events.append(message)
def evaluate(expression):
    result=call("Runtime.evaluate",{"expression":expression,"returnByValue":True,"awaitPromise":True})
    if "exceptionDetails" in result:raise RuntimeError(result["exceptionDetails"])
    return result["result"].get("value")
def wait_for(expression):
    for _ in range(200):
        if evaluate(expression):return
        time.sleep(.05)
    raise TimeoutError(expression)


call("Runtime.enable");call("Log.enable")
call("Emulation.setDeviceMetricsOverride",{"width":1500,"height":1300,"deviceScaleFactor":1,"mobile":False})
wait_for("typeof state !== 'undefined' && state !== null")
evaluate("document.getElementById('domain').value='synthetic';selectDomain();document.getElementById('reset').click()")
wait_for("!busy && state.epoch===0 && state.method_version==='followup_ipv'")
assert evaluate("document.querySelectorAll('#options tr').length")==4
assert evaluate("document.getElementById('quote').maxLength")==300
# Exercise actual source buttons and the odd-step access restriction.
evaluate("document.querySelectorAll('#options tr')[0].querySelector('button').click()")
wait_for("!busy && state.epoch===1")
assert evaluate("state.options.every(o=>!o.feasible)")
bad=requests.post(BASE+"/api/step",json={"choice":1},timeout=20)
assert bad.status_code==400 and "access window" in bad.json()["error"]
assert requests.get(BASE+"/api/state",timeout=20).json()["epoch"]==1
evaluate("document.getElementById('wait').click()")
wait_for("!busy && state.epoch===2")
evaluate("document.querySelectorAll('#options tr')[1].querySelector('button').click()")
wait_for("!busy && state.epoch===3")
evaluate("document.getElementById('wait').click()")
wait_for("!busy && state.epoch===4")
assert evaluate("state.remaining")==[3,2,1]
fill="document.getElementById('report').value='r1';showReport();document.getElementById('quote').value=state.reports.find(r=>r.id==='r1').text;document.getElementById('predicate').value='shared_AB';document.getElementById('onset').value='4';document.getElementById('annotation-form').requestSubmit()"
evaluate(fill)
wait_for("!busy && state.staged!==null")
assert evaluate("state.staged.accepted")
assert evaluate("state.graph.edges.some(e=>e.type==='cites') && state.graph.edges.some(e=>e.type==='proposed_effect')")
assert evaluate("state.options.some(o=>Math.abs(o.before_score-o.score)>1e-10)")
preview={"epoch":evaluate("state.epoch"),"options":evaluate("state.options"),"knowledge":evaluate("state.knowledge")}
evaluate("document.getElementById('discard').click()")
wait_for("!busy && state.staged===null")
assert not evaluate("state.graph.nodes.some(n=>n.kind==='annotation')")
evaluate(fill)
wait_for("!busy && state.staged!==null")
evaluate("choose('claim:operations');document.getElementById('two-step').click()")
assert "shared" in evaluate("document.getElementById('details').textContent")
# The graph and accessible node list share selection state.
evaluate("document.querySelector('#node-list button').click()")
assert evaluate("document.querySelectorAll('#node-list button[aria-pressed=true]').length")==1
assert evaluate("document.documentElement.scrollWidth <= window.innerWidth")
shot=call("Page.captureScreenshot",{"format":"png","captureBeyondViewport":True,
    "clip":{"x":0,"y":0,"width":1500,"height":1500,"scale":1}})
(ROOT/".runtime").mkdir(exist_ok=True)
(ROOT/".runtime/followup_interface_desktop.png").write_bytes(base64.b64decode(shot["data"]))
evaluate("window.exportBlob=null;URL.createObjectURL=(blob)=>{window.exportBlob=blob;return 'blob:test';};HTMLAnchorElement.prototype.click=function(){};document.getElementById('export').click()")
xml=evaluate("window.exportBlob.text()")
import xml.etree.ElementTree as ET
tree=ET.fromstring(xml);ns={"g":"http://www.gexf.net/1.2draft"}
assert len(tree.findall(".//g:node",ns))>8
attributes=tree.findall(".//g:attvalue",ns)
assert any(a.get("for")=="quote" and a.get("value") for a in attributes)
assert any(a.get("for")=="document_sha256" and len(a.get("value", ""))==64 for a in attributes)
assert any(a.get("for")=="relationship" and a.get("value")=="cites" for a in attributes)
node_ids={n.get("id") for n in tree.findall(".//g:node",ns)}
assert all(e.get("source") in node_ids and e.get("target") in node_ids for e in tree.findall(".//g:edge",ns))
# Choose the diagnostic source explicitly, committing the staged annotation.
evaluate("document.querySelectorAll('#options tr')[2].querySelector('button').click()")
wait_for("!busy && state.epoch===5")
assert evaluate("state.ledger[4].human_override===2 && state.ledger[4].intervention.accepted")
assert evaluate("state.observations.some(o=>o.source===2 && o.acquired===4)")
for payload in (
    {"report_id":"r1","predicate":"shared_AB","quote":"fabricated citation","confidence":.8,"onset":4},
    {"report_id":"r1","predicate":"shared_AB","quote":preview["knowledge"][0]["quote"],"confidence":.8,"onset":8}):
    bad=requests.post(BASE+"/api/annotate",json=payload,timeout=20)
    assert bad.status_code==400
assert requests.get(BASE+"/api/state",timeout=20).json()["staged"] is None
call("Emulation.setDeviceMetricsOverride",{"width":390,"height":844,"deviceScaleFactor":1,"mobile":True})
assert evaluate("document.documentElement.scrollWidth <= window.innerWidth")
for epoch in range(5,12):
    response=requests.post(BASE+"/api/step",json={"choice":-1},timeout=20)
    assert response.status_code==200,response.text
    if response.json()["epoch"]==8: assert response.json()["remaining"]==[3,2,1]
assert response.json()["finished"]
assert requests.post(BASE+"/api/step",json={},timeout=20).status_code==400
# Exercise the fresh design's development-only native navigation.
evaluate("document.getElementById('domain').value='real';selectDomain()")
wait_for("document.getElementById('native-case').options.length===63")
evaluate("document.getElementById('reset').click()")
wait_for("!busy && state.domain==='real' && state.epoch===0")
assert evaluate("state.episode_start_utc.startsWith('2023-')")
assert evaluate("Array.from(document.getElementById('predicate').options).map(x=>x.value)")==[
    "rain_likely","rain_unlikely","upstream_rising","downstream_rising","abstain"]
assert evaluate("document.getElementById('onset-field').hidden")
assert evaluate("state.reports.length>0")
# This scripted attestation tests citation plumbing, not expert forecast validity.
evaluate("document.getElementById('quote').value=state.reports.find(r=>r.id===document.getElementById('report').value).text.slice(0,160);document.getElementById('predicate').value='rain_likely';document.getElementById('annotation-form').requestSubmit()")
wait_for("!busy && state.staged!==null")
assert evaluate("state.staged.accepted")
evaluate("document.getElementById('recommended').click()")
wait_for("!busy && state.epoch===1")
assert evaluate("state.ledger[0].intervention.accepted")
assert evaluate("state.knowledge.every(k=>k.onset===99)")
assert evaluate("document.documentElement.scrollWidth <= window.innerWidth")
native={"description":evaluate("state.scenario_description"),"sources":evaluate("state.source_descriptions"),
        "reports":evaluate("state.reports.map(r=>({id:r.id,group:r.group,arrival:r.arrival}))")}
assert not any(e.get("method")=="Runtime.exceptionThrown" for e in events),events
import hashlib
sources=["followup/workbench.py","followup/interface_check.py","interface/server.py","interface/dist/app.js","interface/dist/index.html","interface/dist/style.css"]
result={"checked_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"pass":True,
    "checks":["four scored options render","300-character exact citation contract","odd-step access rejected transactionally",
              "resource renewal at steps 4 and 8","annotation preview changes scores and graph","discard removes only staged knowledge",
              "linked graph/list selection","GEXF retains citation hash and typed relations without dangling edges",
              "operator override commits diagnostic request and annotation","fabricated citation rejected",
              "uncited synthetic onset rejected","desktop/mobile no horizontal overflow","episode completion handled",
              "63 native 2023 scenarios","native scope and sentinel onset","native annotation commits","no JavaScript exceptions"],
    "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources},
    "scope":"Scripted development integration check, not a human participant evaluation or an annotation-truth audit.",
    "preview":preview,"native":native}
(ROOT/"followup/results/interface_validation.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({k:v for k,v in result.items() if k!="preview"},indent=2))
connection.close()
