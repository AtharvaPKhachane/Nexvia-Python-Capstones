from pydantic import BaseModel, Field, model_validator
from typing import Literal
from math import isfinite

class Source(BaseModel):
    id:str=Field(pattern=r"^[a-zA-Z0-9_-]{1,80}$")
    name:str=Field(min_length=1,max_length=120)
    urls:list[str]=Field(min_length=1,max_length=10)
    mode:Literal["static","dynamic"]="static"
    item_selector:str=Field(min_length=1,max_length=200)
    title_selector:str=Field(min_length=1,max_length=200)
    price_selector:str=Field(min_length=1,max_length=200)
    id_attribute:str="data-id"
    currency:str=Field(default="USD",pattern=r"^[A-Z]{3}$")
    max_price:float=Field(default=1000000,gt=0)
    interval_seconds:int=Field(default=0,ge=0,le=86400*30)
    delay_seconds:float=Field(default=1,ge=1,le=60)
    terms_confirmed:bool=False
    @model_validator(mode="after")
    def check(self):
        if not self.terms_confirmed: raise ValueError("Confirm site terms and permission before crawling")
        return self

class Item(BaseModel):
    key:str=Field(min_length=1,max_length=250)
    title:str=Field(min_length=1,max_length=300)
    price:float=Field(ge=0,allow_inf_nan=False)
    currency:str
    url:str
