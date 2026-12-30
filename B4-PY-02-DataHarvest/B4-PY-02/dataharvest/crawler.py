"""Bounded, explicitly allowlisted crawling. Never bypass auth or robots."""
import asyncio, hashlib, ipaddress, os, re, socket, time
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
import httpx
from bs4 import BeautifulSoup
from .models import Source,Item

AGENT="DataHarvestBot"
MAX_BYTES=2_000_000
LAST_REQUEST={}
DEMO_ORIGINS={"http://localhost:8002","http://127.0.0.1:8002","http://dataharvest:8002"}

def check_url(url):
    u=urlsplit(url)
    origin=f"{u.scheme}://{u.netloc}"
    if u.scheme not in ("http","https") or not u.hostname or u.username or u.password or u.fragment:
        raise ValueError("Only plain HTTP(S) URLs without credentials or fragments")
    if origin in DEMO_ORIGINS:
        if not u.path.startswith("/fixture/") and u.path!="/robots.txt": raise ValueError("Only demo fixture paths are allowed")
        return origin
    if origin not in {x.strip() for x in os.getenv("CRAWL_ALLOWED_ORIGINS","").split(",") if x.strip()}:
        raise ValueError("Origin is not allowlisted")
    for info in socket.getaddrinfo(u.hostname,u.port or (443 if u.scheme=="https" else 80)):
        if not ipaddress.ip_address(info[4][0]).is_global: raise ValueError("Private/reserved network destination")
    return origin

def parse(html,source,url):
    soup=BeautifulSoup(html,"html.parser")
    rows=[]; errors=[]
    for i,card in enumerate(soup.select(source.item_selector)[:1000]):
        try:
            title=card.select_one(source.title_selector).get_text(" ",strip=True)
            price_text=card.select_one(source.price_selector).get_text(" ",strip=True)
            match=re.search(r"[-+]?\d[\d,]*(?:\.\d+)?",price_text)
            if not match: raise ValueError("Price is missing")
            price=float(match.group().replace(",",""))
            key=card.get(source.id_attribute) or hashlib.sha256((url+"|"+title).encode()).hexdigest()[:20]
            row=Item(key=str(key),title=" ".join(title.split()),price=price,currency=source.currency,url=url).model_dump()
            if price>source.max_price: raise ValueError("Price exceeds configured quality limit")
            rows.append(row)
        except Exception as e: errors.append({"row":i,"reason":str(e)[:180]})
    return rows,errors

def enrich(rows,previous,source):
    old={r["key"]:r for r in previous}
    unique={}; duplicates=0; conflicts=0; changes=[]; anomalies=[]
    for row in rows:
        key=row["key"]
        if key in unique:
            duplicates+=1
            if unique[key]!=row: conflicts+=1
            continue
        unique[key]=row
        prior=old.get(key)
        if prior is None: changes.append({"key":key,"kind":"new","after":row})
        else:
            fields=[f for f in ("title","price","currency","url") if prior.get(f)!=row.get(f)]
            if fields: changes.append({"key":key,"kind":"updated","fields":fields,"before":prior,"after":row})
            if prior["price"]>0 and abs(row["price"]-prior["price"])/prior["price"]>.5:
                anomalies.append({"key":key,"reason":"Price changed by more than 50%"})
    for key,prior in old.items():
        if key not in unique: changes.append({"key":key,"kind":"removed","before":prior})
    records=[dict(row,source_id=source.id,normalized_title=row["title"].casefold()) for row in unique.values()]
    return records,changes,anomalies,duplicates,conflicts

class Crawler:
    def __init__(self,source):
        self.source=source
        self.robots={}
        self.last=LAST_REQUEST
        self.lock=asyncio.Lock()
        self.bytes=0
        self.proxy=os.getenv("CRAWL_PROXY") or None
    async def throttle(self,origin,delay):
        async with self.lock:
            await asyncio.sleep(max(0,self.last.get(origin,0)+delay-time.monotonic()))
            self.last[origin]=time.monotonic()
    async def request(self,client,url,delay):
        origin=check_url(url)
        await self.throttle(origin,delay)
        async with client.stream("GET",url) as response:
            if 300<=response.status_code<400: raise ValueError("Redirects disabled; configure destination directly")
            body=bytearray()
            async for chunk in response.aiter_bytes():
                body.extend(chunk)
                if len(body)>MAX_BYTES: raise ValueError("Response exceeds byte limit")
            self.bytes+=len(body)
            return response.status_code,body.decode(response.encoding or "utf-8",errors="replace")
    async def permitted(self,client,url):
        origin=check_url(url)
        if origin not in self.robots:
            status,body=await self.request(client,origin+"/robots.txt",self.source.delay_seconds)
            if status==404: body="User-agent: *\nDisallow:"
            elif status!=200: raise ValueError(f"robots.txt unavailable ({status}); crawl denied")
            robot=RobotFileParser(); robot.parse(body.splitlines()); self.robots[origin]=robot
        r=self.robots[origin]
        if not r.can_fetch(AGENT,url): raise ValueError("robots.txt disallows URL")
        rate=r.request_rate(AGENT)
        return origin,max(self.source.delay_seconds,r.crawl_delay(AGENT) or 0,rate.seconds/rate.requests if rate and rate.requests else 0)
    async def collect(self):
        rows=[]; errors=[]; signatures=[]; browser=None
        async with httpx.AsyncClient(headers={"User-Agent":AGENT},timeout=15,follow_redirects=False,proxy=self.proxy,trust_env=False) as client:
            try:
                if self.source.mode=="dynamic":
                    from playwright.async_api import async_playwright
                    async with async_playwright() as p:
                        browser=await p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None,proxy={"server":self.proxy} if self.proxy else None)
                        # One reused browser, one isolated context per page, bounded pool size 1.
                        try:
                            for url in self.source.urls:
                                origin,delay=await self.permitted(client,url)
                                context=await browser.new_context(user_agent=AGENT,service_workers="block")
                                page=await context.new_page()
                                async def route_handler(route):
                                    try:
                                        if route.request.method!="GET" or check_url(route.request.url)!=origin: raise ValueError("Blocked cross-origin or non-GET")
                                        if route.request.is_navigation_request() and route.request.url!=url: raise ValueError("Blocked navigation")
                                        if route.request.resource_type not in ("document","script","xhr","fetch"): raise ValueError("Resource excluded")
                                        o,d=await self.permitted(client,route.request.url)
                                        status,body=await self.request(client,route.request.url,d)
                                        await route.fulfill(status=status,body=body,content_type="text/html" if route.request.resource_type=="document" else "application/javascript" if route.request.resource_type=="script" else "application/json")
                                    except Exception: await route.abort()
                                await page.route("**/*",route_handler)
                                try:
                                    response=await page.goto(url,wait_until="domcontentloaded",timeout=25000)
                                    if response is None or response.status>=400: raise ValueError("Navigation failed")
                                    await page.wait_for_selector(self.source.item_selector,timeout=10000)
                                    html=await page.content()
                                    if len(html.encode())>MAX_BYTES: raise ValueError("Rendered DOM exceeds limit")
                                    self.consume(html,url,rows,errors,signatures)
                                finally: await context.close()
                        finally: await browser.close()
                else:
                    for url in self.source.urls:
                        _,delay=await self.permitted(client,url)
                        status,html=await self.request(client,url,delay)
                        if status!=200: raise ValueError(f"HTTP {status}")
                        self.consume(html,url,rows,errors,signatures)
            finally: pass
        if not rows: raise ValueError("No valid records; snapshot not replaced")
        return rows,errors,signatures
    def consume(self,html,url,rows,errors,signatures):
        parsed,invalid=parse(html,self.source,url)
        if not parsed: raise ValueError("Selector yielded no valid records; check changed layout")
        rows.extend(parsed); errors.extend(invalid)
        soup=BeautifulSoup(html,"html.parser")
        shape="|".join(tag.name+":"+",".join(tag.get("class",[])) for tag in soup.find_all(True)[:10000])
        signatures.append(hashlib.sha256(shape.encode()).hexdigest())
