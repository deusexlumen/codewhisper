"""Local MCP fixture: deliberately no provider/network or real queue."""
import hashlib
import json
from pathlib import Path
import sys
import time

root = Path(sys.argv[1])
state = root / "jobs.json"
mode = sys.argv[2] if len(sys.argv)>2 else "normal"
def reply(message, result):
    print(json.dumps({"jsonrpc":"2.0", "id":message["id"], "result":result}),flush=True)
for line in sys.stdin:
    msg=json.loads(line)
    method=msg["method"]
    if method=="initialize":
        reply(msg,{"protocolVersion":"2025-11-25","capabilities":{"tools":{}}})
    elif method=="tools/list":
        fields={"request_id":{},"model":{}} if mode!="old" else {}
        reply(msg,{"tools":[{"name":"ask_harness","inputSchema":{"properties":fields}},
             {"name":"list_projects"},{"name":"task_status"}]})
    elif method=="tools/call":
        args=msg["params"]["arguments"]
        name=msg["params"]["name"]
        if mode=="malformed":
            print("not json",flush=True)
            continue
        if mode=="hang":
            time.sleep(20)
        jobs=json.loads(state.read_text()) if state.exists() else {}
        if name=="list_projects":
            result={"allowed":{"root":str(root/"allowed")},"private":{"root":str(root/"private")}}
        elif name=="ask_harness":
            assert args["harness"]=="opencode" and args["mode"]=="review"
            assert args["model"]=="opencode/deepseek-v4.1-flash-free"
            tid="mcp-request-"+hashlib.sha256(args["request_id"].encode()).hexdigest()
            if tid in jobs and jobs[tid]["args"]!=args:
                reply(msg,{"isError":True,"content":[{"type":"text","text":"conflict"}]})
                continue
            result={"task_id":tid,"kind":"folder_review","workspace":str(root/args["project"]),
                    "status":"queued","summary":"Queued"}
            jobs[tid]={"args":args,"result":result}
            state.write_text(json.dumps(jobs))
            if mode=="lost":
                sys.exit(0)
        elif name=="task_status":
            result=jobs[args["task_id"]]["result"]
        else:
            raise RuntimeError("unexpected tool")
        reply(msg,{"structuredContent":result})
