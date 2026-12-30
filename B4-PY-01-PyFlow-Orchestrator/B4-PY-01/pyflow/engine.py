import asyncio, os
from datetime import datetime, timedelta, timezone
from common.store import now, uid
from .models import Workflow

TERMINAL = {"success","failed","skipped","interrupted"}

class Engine:
    def __init__(self, db, max_parallel=8):
        self.db = db
        self.pool = asyncio.Semaphore(max_parallel)
        self.jobs = set()
        self.redis = None
        if os.getenv("PYFLOW_REDIS_URL"):
            from redis import Redis
            self.redis = Redis.from_url(os.environ["PYFLOW_REDIS_URL"], socket_timeout=.25, socket_connect_timeout=.25)
    def register(self, workflow):
        old = self.db.get("workflow",workflow.id)
        return self.db.put("workflow", dict(workflow.model_dump(),paused=bool(old and old["paused"]),next_at=None))
    def pause(self,wid,paused):
        w = self.db.get("workflow",wid)
        if not w: raise KeyError(wid)
        w["paused"]=paused
        if not paused: w["next_at"]=None
        return self.db.put("workflow",w)
    def enqueue(self,wid,logical_date=None,trigger="manual"):
        w = self.db.get("workflow",wid)
        if not w: raise KeyError(wid)
        if w["paused"]: raise ValueError("Workflow is paused")
        if len(self.jobs) >= 120: raise ValueError("Run queue is full")
        spec = Workflow.model_validate(w)
        run = {"id":uid(),"workflow_id":wid,"logical_date":logical_date or now(),"trigger":trigger,"state":"queued","created_at":now(),"started_at":None,"ended_at":None,"tasks":{t.id:{"state":"queued","attempt":0,"started_at":None,"ended_at":None,"logs":[],"output":None} for t in spec.tasks}}
        self.db.put("run",run)
        job = asyncio.create_task(self.execute(spec,run))
        self.jobs.add(job)
        job.add_done_callback(self.jobs.discard)
        return run
    def save(self,r):
        self.db.put("run",r)
        if self.redis:
            try:
                import json
                self.redis.publish("pyflow:updates",json.dumps({"id":r["id"],"state":r["state"]}))
            except Exception:
                # Durable database remains the source of truth when Redis is unavailable.
                pass
    def log(self,r,t,msg):
        r["tasks"][t]["logs"].append({"at":now(),"message":msg})
        self.save(r)
    async def gate(self,wid):
        while (self.db.get("workflow",wid) or {}).get("paused"):
            await asyncio.sleep(.2)
    async def action(self,t,attempt,inputs,date):
        await asyncio.sleep(t.seconds)
        if t.action=="fail" or (t.action=="flaky" and attempt==1):
            raise RuntimeError("Intentional demonstration failure")
        if t.action=="extract":
            return [{"product":"A","amount":12},{"product":"B","amount":28},{"product":"A","amount":7}]
        if t.action=="transform":
            rows = next((x for x in inputs if isinstance(x,list)),[])
            return {"total":sum(x["amount"] for x in rows),"rows":len(rows)}
        if t.action=="load": return {"published":True,"logical_date":date,"inputs":inputs}
        return {"validated":True}
    async def task(self,spec,t,r,events):
        s=r["tasks"][t.id]
        try:
            for parent in t.upstream: await events[parent].wait()
            if any(r["tasks"][p]["state"]!="success" for p in t.upstream):
                s.update(state="skipped",ended_at=now())
                self.log(r,t.id,"Upstream failed; task skipped")
                return
            for attempt in range(1,t.retries+2):
                await self.gate(spec.id)
                async with self.pool:
                    s.update(state="running",attempt=attempt,started_at=s["started_at"] or now())
                    self.log(r,t.id,f"Attempt {attempt} started")
                    try:
                        s["output"]=await self.action(t,attempt,[r["tasks"][p]["output"] for p in t.upstream],r["logical_date"])
                    except Exception as exc:
                        self.log(r,t.id,str(exc))
                    else:
                        s.update(state="success",ended_at=now())
                        self.log(r,t.id,"Completed successfully")
                        return
                if attempt<=t.retries:
                    delay=t.backoff*2**(attempt-1)
                    s["state"]="retry_wait"
                    self.log(r,t.id,f"Retry in {delay:.2f} seconds")
                    await asyncio.sleep(delay)
            s.update(state="failed",ended_at=now())
            self.log(r,t.id,"Retry budget exhausted")
            self.db.put("alert",{"id":uid(),"run_id":r["id"],"task_id":t.id,"at":now(),"message":"Task permanently failed","acknowledged":False})
        finally:
            events[t.id].set()
            self.save(r)
    async def execute(self,spec,r):
        r.update(state="running",started_at=now())
        self.save(r)
        events={t.id:asyncio.Event() for t in spec.tasks}
        try:
            await asyncio.gather(*(self.task(spec,t,r,events) for t in spec.tasks))
            r["state"]="success" if all(s["state"]=="success" for s in r["tasks"].values()) else "failed"
        except asyncio.CancelledError:
            r["state"]="interrupted"
            for s in r["tasks"].values():
                if s["state"] not in TERMINAL: s.update(state="interrupted",ended_at=now())
            raise
        finally:
            r["ended_at"]=now()
            self.save(r)
    async def scheduler(self):
        while True:
            current=datetime.now(timezone.utc)
            for w in self.db.all("workflow"):
                if w["paused"] or not w["interval_seconds"]: continue
                if not w["next_at"] or datetime.fromisoformat(w["next_at"])<=current:
                    try: self.enqueue(w["id"],trigger="scheduled")
                    except ValueError: continue
                    w["next_at"]=(current+timedelta(seconds=w["interval_seconds"])).isoformat()
                    self.db.put("workflow",w)
            await asyncio.sleep(1)
    async def close(self):
        for job in list(self.jobs): job.cancel()
        await asyncio.gather(*list(self.jobs),return_exceptions=True)
