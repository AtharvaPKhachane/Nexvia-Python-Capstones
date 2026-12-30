import asyncio,os
from celery import Celery
from common.store import Store
from .models import Source
from .service import execute

app=Celery("dataharvest",broker=os.getenv("REDIS_URL","redis://localhost:6379/0"))
app.conf.update(task_serializer="json",accept_content=["json"],task_ignore_result=True,worker_prefetch_multiplier=1,task_time_limit=1200)
@app.task(name="dataharvest.crawl")
def crawl(run,source):
    asyncio.run(execute(Store("dataharvest"),run,Source.model_validate(source)))
