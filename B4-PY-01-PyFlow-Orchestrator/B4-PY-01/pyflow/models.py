from typing import Literal
from pydantic import BaseModel, Field, model_validator

class Task(BaseModel):
    id: str = Field(min_length=1,max_length=80,pattern=r"^[a-zA-Z0-9_-]+$")
    action: Literal["extract","transform","load","sleep","flaky","fail"]
    upstream: list[str] = Field(default_factory=list)
    retries: int = Field(default=0,ge=0,le=6)
    backoff: float = Field(default=1,gt=0,le=60)
    seconds: float = Field(default=.15,ge=0,le=30)

class Workflow(BaseModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]+$",max_length=80)
    name: str = Field(min_length=1,max_length=120)
    tasks: list[Task] = Field(min_length=1,max_length=40)
    interval_seconds: int = Field(default=0,ge=0,le=86400*30)
    event: str | None = Field(default=None,max_length=80)
    @model_validator(mode="after")
    def validate_graph(self):
        topo(self.tasks)
        return self

def topo(tasks):
    ids = [t.id for t in tasks]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate task IDs")
    remaining = {t.id:set(t.upstream) for t in tasks}
    if any(not deps <= set(ids) for deps in remaining.values()):
        raise ValueError("Unknown upstream task")
    layers = []
    while remaining:
        ready = sorted(k for k,v in remaining.items() if not v)
        if not ready:
            raise ValueError("Cyclic dependency")
        layers.append(ready)
        remaining = {k:v-set(ready) for k,v in remaining.items() if k not in ready}
    return layers
