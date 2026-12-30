"""Trusted Python workflow definition. No remote Python code execution."""
from pyflow.models import Workflow, Task
def sample():
    return Workflow(id="retail-etl", name="Retail ETL pipeline", event="retail.arrived", tasks=[
        Task(id="extract", action="extract", seconds=.5),
        Task(id="clean", action="transform", upstream=["extract"], seconds=.8),
        Task(id="validate", action="flaky", upstream=["extract"], retries=2,backoff=.5,seconds=.5),
        Task(id="publish", action="load", upstream=["clean","validate"],seconds=.5)
    ])
