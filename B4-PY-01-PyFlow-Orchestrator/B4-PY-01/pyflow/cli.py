import argparse,json,os
from urllib.request import Request,urlopen

def main():
    p=argparse.ArgumentParser(description="PyFlow CLI")
    p.add_argument("--url",default=os.getenv("PYFLOW_URL","http://localhost:8001"))
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("list")
    for cmd in ("trigger","pause","resume","status"):
        sub.add_parser(cmd).add_argument("id")
    sub.add_parser("define").add_argument("file")
    b=sub.add_parser("backfill"); b.add_argument("id"); b.add_argument("start"); b.add_argument("end")
    a=p.parse_args()
    body=None; method="GET"
    if a.command=="list": path="/api/workflows"
    elif a.command=="status": path="/api/runs/"+a.id
    elif a.command=="define":
        path="/api/workflows"; method="POST"; body=json.load(open(a.file))
    else:
        path=f"/api/workflows/{a.id}/{a.command}"; method="POST"
        if a.command=="backfill": body={"start":a.start,"end":a.end}
    req=Request(a.url+path,data=json.dumps(body).encode() if body is not None else None,method=method,headers={"X-API-Key":os.getenv("API_KEY","local-demo-key"),"Content-Type":"application/json"})
    with urlopen(req,timeout=30) as resp: print(json.dumps(json.load(resp),indent=2))
if __name__=="__main__": main()
