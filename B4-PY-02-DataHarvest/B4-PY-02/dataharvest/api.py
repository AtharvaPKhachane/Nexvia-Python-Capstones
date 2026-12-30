import asyncio,csv,io,os
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI,HTTPException,Depends,Query
from fastapi.responses import HTMLResponse,PlainTextResponse,JSONResponse,Response
from fastapi.staticfiles import StaticFiles
from common.store import Store,now
from common.security import require_key
from .models import Source
from .service import Service

def create_app(db=None):
    db=db or Store("dataharvest")
    service=Service(db)
    @asynccontextmanager
    async def lifespan(app):
        if service.local:
            for r in db.all("crawl"):
                if r["state"] in ("queued","running"):
                    r.update(state="interrupted",ended_at=now()); db.put("crawl",r)
        base=os.getenv("DEMO_BASE_URL","http://localhost:8002")
        for mode in ("static","dynamic"):
            if not db.get("source","demo-"+mode):
                service.register(Source(id="demo-"+mode,name=f"Demo catalog ({mode})",urls=[base+"/fixture/"+mode],mode=mode,item_selector=".product",title_selector=".title",price_selector=".price",terms_confirmed=True))
        scheduler=asyncio.create_task(service.scheduler())
        yield
        scheduler.cancel(); await asyncio.gather(scheduler,return_exceptions=True)
        await service.close()
    app=FastAPI(title="DataHarvest",version="1.0.0",lifespan=lifespan)
    auth=[Depends(require_key)]
    @app.get("/health")
    def health(): return {"status":"ok"}
    @app.get("/robots.txt",response_class=PlainTextResponse)
    def robots(): return "User-agent: *\nDisallow: /fixture/private\nDisallow: /api/\n"
    def catalog():
        version=(db.get("fixture","version") or {"value":1})["value"]
        items=[("A","Wireless mouse","19.99" if version%2 else "29.99"),("B","Keyboard","49.50"),("C","USB hub","24.00")]
        if version%2==0: items.append(("D","Laptop stand","35.00"))
        return "".join(f'<article class="product" data-id="{i}"><h2 class="title">{t}</h2><p class="price">${p}</p></article>' for i,t,p in items)
    @app.get("/fixture/static",response_class=HTMLResponse)
    def fixture_static(): return "<html><body>"+catalog()+"</body></html>"
    @app.get("/fixture/dynamic",response_class=HTMLResponse)
    def fixture_dynamic():
        import json
        return "<html><body><main id='catalog'></main><script>setTimeout(()=>document.querySelector('#catalog').innerHTML="+json.dumps(catalog())+",300)</script></body></html>"
    @app.get("/fixture/private",response_class=HTMLResponse)
    def fixture_private(): return "<p>Robots disallows this path</p>"
    @app.post("/api/fixture/advance",dependencies=auth)
    def advance():
        v=(db.get("fixture","version") or {"value":1})["value"]+1
        return db.put("fixture",{"id":"version","value":v})
    @app.get("/api/sources",dependencies=auth)
    def sources(): return db.all("source")
    @app.post("/api/sources",dependencies=auth,status_code=201)
    async def register(s:Source):
        try: return service.register(s)
        except ValueError as e: raise HTTPException(422,str(e))
    @app.post("/api/sources/{sid}/trigger",dependencies=auth,status_code=202)
    async def trigger(sid:str):
        try: return service.trigger(sid)
        except KeyError: raise HTTPException(404,"Unknown source")
        except ValueError as e: raise HTTPException(409,str(e))
    @app.get("/api/runs",dependencies=auth)
    def runs(): return sorted(db.all("crawl"),key=lambda r:r["created_at"],reverse=True)[:200]
    @app.get("/api/runs/{rid}",dependencies=auth)
    def run(rid:str):
        r=db.get("crawl",rid)
        if not r: raise HTTPException(404,"Unknown run")
        return r
    @app.get("/api/snapshots/{rid}",dependencies=auth)
    def snapshot(rid:str):
        data=db.get("snapshot_history",rid)
        if not data: raise HTTPException(404,"No successful snapshot for run")
        return data
    def records(source,q,min_price,max_price):
        rows=[r for s in db.all("snapshot") if not source or s["id"]==source for r in s["records"]]
        return [r for r in rows if (not q or q.casefold() in r["normalized_title"]) and (min_price is None or r["price"]>=min_price) and (max_price is None or r["price"]<=max_price)]
    @app.get("/api/datasets",dependencies=auth)
    def dataset(source:str|None=None,q:str="",min_price:float|None=None,max_price:float|None=None,offset:int=Query(0,ge=0),limit:int=Query(50,ge=1,le=500)):
        rows=records(source,q,min_price,max_price)
        return {"total":len(rows),"offset":offset,"limit":limit,"items":rows[offset:offset+limit]}
    @app.get("/api/export/{fmt}",dependencies=auth)
    def export(fmt:str,source:str|None=None,q:str="",min_price:float|None=None,max_price:float|None=None):
        rows=records(source,q,min_price,max_price)
        if fmt=="json": return JSONResponse(rows,headers={"Content-Disposition":"attachment; filename=dataset.json"})
        if fmt!="csv": raise HTTPException(404,"Use csv or json")
        buf=io.StringIO()
        fields=["source_id","key","title","normalized_title","price","currency","url"]
        writer=csv.DictWriter(buf,fieldnames=fields,extrasaction="ignore"); writer.writeheader()
        for row in rows:
            writer.writerow({k:("'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@","\t","\r")) else v) for k,v in row.items()})
        return Response(buf.getvalue(),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=dataset.csv"})
    app.mount("/",StaticFiles(directory=Path(__file__).resolve().parents[1]/"frontend",html=True),name="console")
    return app
