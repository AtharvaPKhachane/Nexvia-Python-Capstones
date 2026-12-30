import time
import pytest
from fastapi.testclient import TestClient
from common.store import Store
from pyflow.models import Workflow,Task,topo
from pyflow.api import create_app

H={"X-API-Key":"local-demo-key"}
def wait(c,rid):
    for _ in range(200):
        run=c.get("/api/runs/"+rid,headers=H).json()
        if run["state"] not in ("running","queued"): return run
        time.sleep(.025)
    raise AssertionError("run timeout")
def test_graph_cycle_and_unknown():
    with pytest.raises(ValueError): Workflow(id="x",name="x",tasks=[Task(id="a",action="sleep",upstream=["b"]),Task(id="b",action="sleep",upstream=["a"])])
    with pytest.raises(ValueError): Workflow(id="x",name="x",tasks=[Task(id="a",action="sleep",upstream=["missing"])])
    assert topo([Task(id="a",action="sleep"),Task(id="b",action="sleep",upstream=["a"]),Task(id="c",action="sleep",upstream=["a"])])==[["a"],["b","c"]]
def test_retry_parallel_backfill_pause(tmp_path):
    with TestClient(create_app(Store("pyflow","sqlite:///"+str(tmp_path/"p.db")))) as c:
        assert c.get("/api/workflows").status_code==401
        assert c.get("/api/workflows",headers=H).status_code==200
        r=c.post("/api/workflows/retail-etl/trigger",headers=H).json(); run=wait(c,r["id"])
        assert run["state"]=="success"
        t=run["tasks"]
        assert t["validate"]["attempt"]==2
        assert t["clean"]["started_at"]<t["validate"]["ended_at"] and t["validate"]["started_at"]<t["clean"]["ended_at"]
        assert t["publish"]["started_at"]>=max(t["clean"]["ended_at"],t["validate"]["ended_at"])
        c.post("/api/workflows/retail-etl/pause",headers=H)
        assert c.post("/api/workflows/retail-etl/trigger",headers=H).status_code==409
        c.post("/api/workflows/retail-etl/resume",headers=H)
        rs=c.post("/api/workflows/retail-etl/backfill",headers=H,json={"start":"2026-12-01","end":"2026-12-02"}).json()
        assert [r["logical_date"] for r in rs]==["2026-12-01","2026-12-02"]
        assert all(wait(c,r["id"])["state"]=="success" for r in rs)
def test_failure_alert_and_event(tmp_path):
    with TestClient(create_app(Store("pyflow","sqlite:///"+str(tmp_path/"p.db")))) as c:
        spec={"id":"failcase","name":"Failure case","event":"test","tasks":[{"id":"broken","action":"fail","seconds":0},{"id":"downstream","action":"load","upstream":["broken"]}]}
        assert c.post("/api/workflows",json=spec,headers=H).status_code==201
        r=c.post("/api/events/test",headers=H).json()[0]
        run=wait(c,r["id"])
        assert run["state"]=="failed" and run["tasks"]["downstream"]["state"]=="skipped"
        assert c.get("/api/alerts",headers=H).json()[0]["task_id"]=="broken"
def test_schedule(tmp_path):
    with TestClient(create_app(Store("pyflow","sqlite:///"+str(tmp_path/"p.db")))) as c:
        c.post("/api/workflows",headers=H,json={"id":"scheduled","name":"Scheduled","interval_seconds":2,"tasks":[{"id":"a","action":"sleep","seconds":0}]})
        for _ in range(80):
            runs=c.get("/api/runs",headers=H).json()
            if any(r["workflow_id"]=="scheduled" and r["state"]=="success" for r in runs): break
            time.sleep(.05)
        else: raise AssertionError("scheduled run did not execute")
def test_active_pause_and_resume(tmp_path):
    with TestClient(create_app(Store("pyflow","sqlite:///"+str(tmp_path/"p.db")))) as c:
        c.post("/api/workflows",headers=H,json={"id":"pausable","name":"Pause test","tasks":[{"id":"a","action":"sleep","seconds":.4},{"id":"b","action":"sleep","upstream":["a"],"seconds":0}]})
        r=c.post("/api/workflows/pausable/trigger",headers=H).json()
        c.post("/api/workflows/pausable/pause",headers=H)
        time.sleep(.65)
        paused=c.get("/api/runs/"+r["id"],headers=H).json()
        assert paused["tasks"]["b"]["state"]=="queued"
        c.post("/api/workflows/pausable/resume",headers=H)
        assert wait(c,r["id"])["state"]=="success"
