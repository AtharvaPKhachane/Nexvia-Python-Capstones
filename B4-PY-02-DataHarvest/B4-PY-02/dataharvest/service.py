import asyncio,os
from datetime import datetime,timedelta,timezone
from common.store import now,uid,Store
from .models import Source
from .crawler import Crawler,enrich,check_url

async def execute(db,r,source):
    r.update(state="running",started_at=now())
    db.put("crawl",r)
    crawler=Crawler(source)
    try:
        rows,invalid,signatures=await crawler.collect()
        prior=db.get("snapshot",source.id) or {"records":[],"signatures":[]}
        records,changes,anomalies,dupes,conflicts=enrich(rows,prior["records"],source)
        r.update(state="success",records=len(records),invalid=invalid,duplicates=dupes,conflicts=conflicts,changes=changes,anomalies=anomalies,layout_changed=bool(prior["signatures"] and prior["signatures"]!=signatures))
        if invalid:
            # Avoid treating malformed observations as confirmed removals.
            changes=[c for c in changes if c["kind"]!="removed"]
            r["changes"]=changes
        snapshot={"id":source.id,"run_id":r["id"],"records":records,"signatures":signatures,"at":now()}
        db.put("snapshot_history",dict(snapshot,id=r["id"],source_id=source.id))
        db.put("snapshot",snapshot)
    except asyncio.CancelledError:
        r.update(state="interrupted",error="Service stopped")
        raise
    except Exception as exc:
        r.update(state="failed",error=str(exc)[:500])
    finally:
        r.update(ended_at=now(),bytes=crawler.bytes,proxy_health=("request succeeded" if r["state"]=="success" else "unverified / crawl failed") if crawler.proxy else "direct (no proxy configured)")
        db.put("crawl",r)
    return r

class Service:
    def __init__(self,db):
        self.db=db; self.jobs=set(); self.pool=asyncio.Semaphore(1)
        self.local=os.getenv("CRAWL_EXECUTOR","local")!="celery"
    def register(self,source):
        for url in source.urls: check_url(url)
        return self.db.put("source",dict(source.model_dump(),next_at=None))
    def trigger(self,sid):
        s=self.db.get("source",sid)
        if not s: raise KeyError(sid)
        if any(r["source_id"]==sid and r["state"] in ("queued","running") for r in self.db.all("crawl")): raise ValueError("Source already has an active crawl")
        if sum(r["state"] in ("queued","running") for r in self.db.all("crawl"))>=20: raise ValueError("Crawl queue full")
        r={"id":uid(),"source_id":sid,"state":"queued","created_at":now(),"started_at":None,"ended_at":None,"bytes":0,"records":0,"changes":[],"anomalies":[],"invalid":[],"duplicates":0,"conflicts":0}
        self.db.put("crawl",r)
        if self.local:
            async def queued():
                try:
                    async with self.pool:
                        await execute(self.db,r,Source.model_validate(s))
                except asyncio.CancelledError:
                    if r["state"]=="queued":
                        r.update(state="interrupted",ended_at=now()); self.db.put("crawl",r)
                    raise
            job=asyncio.create_task(queued())
            self.jobs.add(job); job.add_done_callback(self.jobs.discard)
        else:
            try:
                from .worker import crawl
                crawl.delay(r,s)
            except Exception as e:
                r.update(state="failed",error="Broker unavailable",ended_at=now()); self.db.put("crawl",r)
                raise ValueError("Broker unavailable") from e
        return r
    async def scheduler(self):
        while True:
            current=datetime.now(timezone.utc)
            for s in self.db.all("source"):
                if not s["interval_seconds"]: continue
                if not s["next_at"] or datetime.fromisoformat(s["next_at"])<=current:
                    try: self.trigger(s["id"])
                    except ValueError: continue
                    s["next_at"]=(current+timedelta(seconds=s["interval_seconds"])).isoformat()
                    self.db.put("source",s)
            await asyncio.sleep(1)
    async def close(self):
        for job in list(self.jobs): job.cancel()
        await asyncio.gather(*list(self.jobs),return_exceptions=True)
