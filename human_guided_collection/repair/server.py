"""Loopback-only development workbench. Use an SSH tunnel to the GPU host."""
import argparse
import json
import mimetypes
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
from urllib.parse import urlparse
from .workbench import Workbench
from .network import gexf

STATIC=Path(__file__).resolve().parent/"interface"


class Handler(BaseHTTPRequestHandler):
    def send(self,data,status=200,kind="application/json"):
        if isinstance(data,(dict,list)):data=json.dumps(data,allow_nan=False)
        if isinstance(data,str):data=data.encode()
        self.send_response(status);self.send_header("Content-Type",kind);self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers();self.wfile.write(data)

    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/api/state":return self.send(self.server.workbench.state())
        if path=="/api/export.json":return self.send(self.server.workbench.state())
        if path=="/api/export.gexf":return self.send(gexf(self.server.workbench.state()["graph"]),kind="application/xml")
        name="index.html" if path=="/" else path.lstrip("/")
        file=(STATIC/name).resolve()
        if file.parent!=STATIC or not file.is_file():return self.send({"error":"Not found"},404)
        return self.send(file.read_bytes(),kind=mimetypes.guess_type(str(file))[0] or "application/octet-stream")

    def do_POST(self):
        try:
            origin=self.headers.get("Origin")
            if origin and urlparse(origin).netloc!=self.headers.get("Host"):raise ValueError("Cross-origin request rejected")
            length=int(self.headers.get("Content-Length","0"))
            if not 0<length<=8192:raise ValueError("Invalid request size")
            data=json.loads(self.rfile.read(length));workbench=self.server.workbench
            path=urlparse(self.path).path
            if path=="/api/reset":workbench.reset(data.get("domain","synthetic"),data.get("index",0))
            elif path=="/api/request":workbench.request(data["action"])
            elif path=="/api/annotate":workbench.annotate(data["operation"],data.get("quote",""))
            elif path=="/api/commit":workbench.commit()
            elif path=="/api/discard":workbench.staged=None
            else:raise ValueError("Unknown action")
            return self.send(workbench.state())
        except (ValueError,TypeError,KeyError) as e:return self.send({"error":str(e)},400)


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--port",type=int,default=8767);args=parser.parse_args()
    server=HTTPServer(("127.0.0.1",args.port),Handler);server.workbench=Workbench()
    print(f"Development workbench: http://127.0.0.1:{args.port}",flush=True)
    server.serve_forever()
