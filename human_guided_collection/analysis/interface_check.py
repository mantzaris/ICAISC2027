"""Browser integration check against the live CUDA workbench through an SSH tunnel.

Requires an already-started Chromium debugging endpoint, requests and websocket-client.
This operates only on development demonstration state.
"""
import base64
import datetime as dt
import json
from pathlib import Path
import time
import requests
import websocket

ROOT=Path(__file__).resolve().parents[1]
BASE="http://127.0.0.1:18777"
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
call("Emulation.setDeviceMetricsOverride",{"width":1500,"height":1200,"deviceScaleFactor":1,"mobile":False})
wait_for("typeof state !== 'undefined' && state !== null")
evaluate("document.getElementById('domain').value='synthetic';selectDomain();document.getElementById('reset').click()")
wait_for("!busy && state.epoch===0")
assert evaluate("document.querySelectorAll('#options tr').length")==4
for epoch in range(3):
    evaluate("document.getElementById('recommended').click()")
    wait_for(f"!busy && state.epoch==={epoch+1}")
evaluate("document.getElementById('report').value='r1';showReport();document.getElementById('quote').value=state.reports.find(r=>r.id==='r1').text.split('. ')[0]+'.';document.getElementById('predicate').value='shared_AB';document.getElementById('annotation-form').requestSubmit()")
wait_for("!busy && state.staged!==null")
assert evaluate("state.staged.accepted")
assert evaluate("state.graph.edges.some(e=>e.type==='cites')")
assert evaluate("state.graph.edges.some(e=>e.type==='proposed_effect')")
evaluate("choose('claim:operations');document.getElementById('two-step').click()")
assert "shared" in evaluate("document.getElementById('details').textContent")
preview={"epoch":evaluate("state.epoch"),"options":evaluate("state.options"),"knowledge":evaluate("state.knowledge")}
evaluate("document.getElementById('recommended').click()")
wait_for("!busy && state.epoch===4")
assert evaluate("state.ledger[3].intervention.accepted")
assert evaluate("state.graph.nodes.some(n=>n.kind==='annotation')")
assert evaluate("document.documentElement.scrollWidth <= window.innerWidth")
shot=call("Page.captureScreenshot",{"format":"png","captureBeyondViewport":True,
    "clip":{"x":0,"y":0,"width":1500,"height":1120,"scale":1}})
(ROOT/".runtime").mkdir(exist_ok=True)
(ROOT/".runtime/interface_desktop.png").write_bytes(base64.b64decode(shot["data"]))
# Capture exported XML in memory, avoiding a browser download dependency.
evaluate("window.exportBlob=null;URL.createObjectURL=(blob)=>{window.exportBlob=blob;return 'blob:test';};HTMLAnchorElement.prototype.click=function(){};document.getElementById('export').click()")
xml=evaluate("window.exportBlob.text()")
import xml.etree.ElementTree as ET
tree=ET.fromstring(xml)
assert len(tree.findall(".//{http://www.gexf.net/1.2draft}node"))>8
attributes=tree.findall(".//{http://www.gexf.net/1.2draft}attvalue")
assert any(a.get("for")=="quote" and a.get("value") for a in attributes)
assert any(a.get("for")=="document_sha256" and len(a.get("value", ""))==64 for a in attributes)
assert any(a.get("for")=="relationship" and a.get("value")=="cites" for a in attributes)
call("Emulation.setDeviceMetricsOverride",{"width":390,"height":844,"deviceScaleFactor":1,"mobile":True})
assert evaluate("document.documentElement.scrollWidth <= window.innerWidth")
bad=requests.post(BASE+"/api/annotate",json={"report_id":"r1","predicate":"shared_AB","quote":"fabricated citation",
    "confidence":.8,"select":-1,"reason":"negative validation check"},timeout=10)
assert bad.status_code==400
for epoch in range(4,12):
    response=requests.post(BASE+"/api/step",json={"choice":-1},timeout=20)
    assert response.status_code==200,response.text
    if response.json()["epoch"]==10:
        report=next(r for r in response.json()["reports"] if r["id"]=="r1")
        expired=requests.post(BASE+"/api/annotate",json={"report_id":"r1","predicate":"shared_AB",
            "quote":report["text"][:160],"confidence":.8,"select":-1,"reason":"expiry validation check"},timeout=10)
        assert expired.status_code==400 and "expired" in expired.json()["error"]
        evaluate("api('/api/state')")
        wait_for("!busy && state.epoch===10")
        assert "Expired" in evaluate("document.getElementById('report-meta').textContent")
        assert not evaluate("state.staged")
assert response.json()["finished"]
assert requests.post(BASE+"/api/step",json={},timeout=10).status_code==400
# Exercise original native reports through the same human controls, using only
# the chronological development year. No held-out outcome enters this demo.
evaluate("document.getElementById('domain').value='real';selectDomain()")
wait_for("document.getElementById('native-case').options.length===64")
evaluate("document.getElementById('reset').click()")
wait_for("!busy && state.domain==='real' && state.epoch===0")
assert evaluate("state.episode_start_utc.startsWith('2023-')")
assert evaluate("Array.from(document.getElementById('predicate').options).map(x=>x.value)")==["high_flow","low_flow","abstain"]
assert evaluate("state.reports.length>0")
evaluate("document.getElementById('quote').value=state.reports.find(r=>r.id===document.getElementById('report').value).text.slice(0,160);document.getElementById('predicate').value='high_flow';document.getElementById('annotation-form').requestSubmit()")
wait_for("!busy && state.staged!==null")
assert evaluate("state.staged.accepted")
evaluate("document.getElementById('recommended').click()")
wait_for("!busy && state.epoch===1")
assert evaluate("state.ledger[0].intervention.accepted")
assert evaluate("!state.options.find(o=>o.id===state.ledger[0].action).feasible")
assert evaluate("document.documentElement.scrollWidth <= window.innerWidth")
native={"description":evaluate("state.scenario_description"),"sources":evaluate("state.source_descriptions"),
        "reports":evaluate("state.reports.map(r=>({id:r.id,group:r.group,arrival:r.arrival}))")}
errors=[e for e in events if e.get("method")=="Runtime.exceptionThrown"]
assert not errors,errors
result={"checked_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"pass":True,
    "checks":["desktop renders four choices","report arrives causally","citation preview updates graph",
              "operator annotation commits through CUDA controller","node/list navigation",
              "GEXF preserves typed nodes, citation, hash and relationships","desktop/mobile no horizontal overflow",
              "fabricated citation rejected","expired report cannot reactivate knowledge",
              "episode completion handled","no JavaScript exceptions",
              "64 native development scenarios available","native report annotation commits",
              "native once-per-source constraint","native mobile layout"],
    "preview":preview,"native":native}
(ROOT/"results/interface_validation.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({k:v for k,v in result.items() if k!="preview"},indent=2))
connection.close()
