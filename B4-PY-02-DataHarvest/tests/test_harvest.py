import asyncio,pytest,httpx
from dataharvest.models import Source
from dataharvest.crawler import Crawler,check_url,parse,enrich
from dataharvest.api import create_app
from common.store import Store
from fastapi.testclient import TestClient
from unittest.mock import patch

def source(**kw):
    return Source(**dict(dict(id="test",name="Catalog",urls=["http://localhost:8002/fixture/static"],item_selector=".product",title_selector=".title",price_selector=".price",terms_confirmed=True),**kw))
def test_schema_permissions():
    with pytest.raises(ValueError): source(terms_confirmed=False)
    with pytest.raises(ValueError): check_url("http://169.254.169.254/latest")
    with pytest.raises(ValueError): check_url("http://localhost:8002/api/sources")
def test_parse_dedup_change_quality():
    html='<div class="product" data-id="A"><b class="title">Mouse</b><i class="price">$20</i></div><div class="product" data-id="A"><b class="title">Mouse</b><i class="price">$20</i></div><div class="product"><b class="title">Bad</b><i class="price">-5</i></div>'
    rows,invalid=parse(html,source(),"http://localhost:8002/fixture/static")
    assert len(rows)==2 and len(invalid)==1
    prev=[dict(rows[0],price=10),{"key":"gone","title":"Gone","price":2}]
    records,changes,anomalies,dupes,conflicts=enrich(rows,prev,source())
    assert len(records)==1 and dupes==1 and conflicts==0
    assert {v["kind"] for v in changes}=={"updated","removed"}
    assert len(anomalies)==1
def test_robots():
    async def go():
        crawler=Crawler(source(urls=["http://localhost:8002/fixture/private"]))
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r:httpx.Response(200,text="User-agent: *\nDisallow: /fixture/private"))) as c:
            with pytest.raises(ValueError,match="robots.txt disallows"): await crawler.permitted(c,crawler.source.urls[0])
    asyncio.run(go())
def test_api_security_pagination_csv(tmp_path):
    db=Store("dataharvest","sqlite:///"+str(tmp_path/"h.db"))
    db.put("snapshot",{"id":"test","records":[{"source_id":"test","key":"A","title":"=SUM(1,2)","normalized_title":"=sum(1,2)","price":10,"currency":"USD","url":"http://localhost:8002/fixture/static"},{"source_id":"test","key":"B","title":"Mouse","normalized_title":"mouse","price":20,"currency":"USD","url":"http://localhost:8002/fixture/static"}]})
    with TestClient(create_app(db)) as c:
        h={"X-API-Key":"local-demo-key"}
        assert c.get("/api/datasets").status_code==401
        assert c.get("/api/datasets?q=mouse",headers=h).json()["total"]==1
        assert c.get("/api/datasets?limit=1",headers=h).json()["total"]==2
        assert len(c.get("/api/datasets?limit=1",headers=h).json()["items"])==1
        assert "'=SUM" in c.get("/api/export/csv",headers=h).text
        assert len(c.get("/api/export/json",headers=h).json())==2
def test_scheduled_crawl_and_snapshot(tmp_path):
    import time
    db=Store("dataharvest","sqlite:///"+str(tmp_path/"h.db"))
    async def collect_stub(self):
        return [{"key":"a","title":"Example","price":12.0,"currency":"USD","url":"http://localhost:8002/fixture/static"}],[],["layout"]
    with patch.object(Crawler,"collect",collect_stub), TestClient(create_app(db)) as c:
        header={"X-API-Key":"local-demo-key"}
        assert c.post("/api/sources",headers=header,json=source(interval_seconds=60).model_dump()).status_code==201
        for _ in range(80):
            runs=c.get("/api/runs",headers=header).json()
            if runs and runs[0]["state"]=="success": break
            time.sleep(.05)
        else: raise AssertionError("Scheduled crawl not completed")
        assert c.get("/api/snapshots/"+runs[0]["id"],headers=header).json()["records"][0]["key"]=="a"
