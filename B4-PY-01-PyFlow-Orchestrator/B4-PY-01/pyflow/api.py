import asyncio, os
from contextlib import asynccontextmanager
from datetime import date,timedelta
from pathlib import Path
from fastapi import FastAPI, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from common.security import require_key
from common.store import Store,now
from .models import Workflow,topo
from .engine import Engine
from workflows.sample import sample

def create_app(db=None):
    db=db or Store("pyflow")
    engine=Engine(db)
    @asynccontextmanager
    async def lifespan(app):
        for r in db.all("run"):
            if r["state"] in ("queued","running"):
                r.update(state="interrupted",ended_at=now())
                for s in r["tasks"].values():
                    if s["state"] in ("queued","running","retry_wait"): s.update(state="interrupted",ended_at=now())
                db.put("run",r)
        if not db.get("workflow","retail-etl"): engine.register(sample())
        scheduler=asyncio.create_task(engine.scheduler())
        yield
        scheduler.cancel()
        await asyncio.gather(scheduler,return_exceptions=True)
        await engine.close()
    app=FastAPI(title="PyFlow Orchestrator",version="1.0.0",lifespan=lifespan)
    auth=[Depends(require_key)]
    def need(kind,key):
        value=db.get(kind,key)
        if value is None: raise HTTPException(404,"Not found")
        return value
    @app.get("/health")
    def health(): return {"status":"ok"}
    @app.get("/api/workflows",dependencies=auth)
    def workflows(): return db.all("workflow")
    @app.post("/api/workflows",dependencies=auth,status_code=201)
    async def register(w:Workflow): return engine.register(w)
    @app.get("/api/workflows/{wid}/graph",dependencies=auth)
    def graph(wid:str):
        w=Workflow.model_validate(need("workflow",wid))
        return {"layers":topo(w.tasks),"tasks":w.model_dump()["tasks"]}
    @app.post("/api/workflows/{wid}/trigger",dependencies=auth,status_code=202)
    async def trigger(wid:str):
        need("workflow",wid)
        try: return engine.enqueue(wid)
        except ValueError as e: raise HTTPException(409,str(e))
    @app.post("/api/workflows/{wid}/pause",dependencies=auth)
    async def pause(wid:str): need("workflow",wid); return engine.pause(wid,True)
    @app.post("/api/workflows/{wid}/resume",dependencies=auth)
    async def resume(wid:str): need("workflow",wid); return engine.pause(wid,False)
    @app.post("/api/events/{event}",dependencies=auth,status_code=202)
    async def emit(event:str):
        return [engine.enqueue(w["id"],trigger="event") for w in db.all("workflow") if w.get("event")==event and not w["paused"] and len(engine.jobs)<120]
    class Backfill(BaseModel):
        start:date
        end:date
    @app.post("/api/workflows/{wid}/backfill",dependencies=auth,status_code=202)
    async def backfill(wid:str,b:Backfill):
        need("workflow",wid)
        span=(b.end-b.start).days
        if not 0<=span<=90: raise HTTPException(422,"Choose 1–91 inclusive days")
        if len(engine.jobs)+span+1>120: raise HTTPException(409,"Queue capacity exceeded")
        try: return [engine.enqueue(wid,(b.start+timedelta(days=i)).isoformat(),"backfill") for i in range(span+1)]
        except ValueError as e: raise HTTPException(409,str(e))
    @app.get("/api/runs",dependencies=auth)
    def runs(): return sorted(db.all("run"),key=lambda r:r["created_at"],reverse=True)[:200]
    @app.get("/api/runs/{rid}",dependencies=auth)
    def run(rid:str): return need("run",rid)
    @app.get("/api/alerts",dependencies=auth)
    def alerts(): return db.all("alert")
    app.mount("/",StaticFiles(directory=Path(__file__).resolve().parents[1]/"frontend",html=True),name="console")
    return app
