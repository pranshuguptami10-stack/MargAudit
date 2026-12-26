from datetime import datetime
from typing import Literal
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from .models import ComplaintStatus

class UserCreate(BaseModel): name: str=Field(min_length=1,max_length=160); email: EmailStr; password: str=Field(min_length=10,max_length=128)
class Login(BaseModel): email: EmailStr; password: str
class UserOut(BaseModel): model_config=ConfigDict(from_attributes=True); id:int; name:str; email:EmailStr; role:str
class RoadOut(BaseModel): id:int; source_id:str|None=None; name:str|None=None; classification:str|None=None; surface:str|None=None; length_m:float|None=None; source:str; source_url:str|None=None; verified:bool
class ProjectCreate(BaseModel): name:str=Field(min_length=1,max_length=400); tender_number:str|None=None; department:str|None=None; location:str|None=None; status:str|None=None; official_source_url:str|None=None; is_demo:bool=False
class ComplaintCreate(BaseModel): road_id:int|None=None; category:Literal["Potholes","Damaged roads","Poor construction","Waterlogging","Broken drainage","Other road-related issues"]; description:str=Field(min_length=8,max_length=4000); latitude:float|None=Field(default=None,ge=-90,le=90); longitude:float|None=Field(default=None,ge=-180,le=180)
class ComplaintOut(BaseModel): model_config=ConfigDict(from_attributes=True); id:int; reference:str; road_id:int|None; category:str; description:str; status:ComplaintStatus; latitude:float|None; longitude:float|None; created_at:datetime
class ComplaintPatch(BaseModel): status:ComplaintStatus
class FinanceCreate(BaseModel): project_id:int; measure:str=Field(pattern="^(estimated_cost|sanctioned|awarded|actual_expenditure)$"); amount:Decimal=Field(ge=0,max_digits=16,decimal_places=2); source_document_id:int
class DocumentCreate(BaseModel): project_id:int; title:str; url:str; document_type:str|None=None
