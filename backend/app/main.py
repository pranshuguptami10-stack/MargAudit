import json, os, secrets, time
from pathlib import Path
from uuid import uuid4
from fastapi import FastAPI, Depends, HTTPException, Query, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import func, select, text, extract
from sqlalchemy.orm import Session
from geoalchemy2.functions import ST_AsGeoJSON, ST_DWithin, ST_MakeEnvelope, ST_SetSRID, ST_Point
from shapely.geometry import shape, MultiLineString
from .config import settings
from .database import get_db
from .models import *
from .schemas import *
from .security import *

app=FastAPI(title="MargAudit API",version="0.1.0",description="Road transparency and citizen accountability for Gwalior.")
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in settings.cors_origins.split(",")],allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
Path(settings.upload_dir).mkdir(parents=True,exist_ok=True)
_rate_state={}
@app.middleware("http")
async def rate_limit(request,call_next):
    client=request.client.host if request.client else "unknown";scope="auth" if request.url.path.startswith("/api/auth/") else "general";limit=8 if scope=="auth" else 240;key=(client,scope);now=time.monotonic();start,count=_rate_state.get(key,(now,0))
    if now-start>=60:start,count=now,0
    count+=1;_rate_state[key]=(start,count)
    if count>limit:return JSONResponse({"detail":"Rate limit exceeded. Try again shortly."},status_code=429,headers={"Retry-After":str(max(1,int(60-(now-start))))})
    return await call_next(request)

@app.get("/api/health")
def health(db:Session=Depends(get_db)):
    try: db.execute(text("SELECT 1")); return {"status":"ok","database":"connected"}
    except Exception: raise HTTPException(503,"Database unavailable")

@app.post("/api/auth/register",response_model=UserOut,status_code=201)
def register(payload:UserCreate,db:Session=Depends(get_db)):
    if db.scalar(select(User).where(User.email==payload.email)): raise HTTPException(409,"Email is already registered")
    user=User(name=payload.name,email=payload.email,password_hash=hash_password(payload.password)); db.add(user); db.commit(); db.refresh(user); return user
@app.post("/api/auth/token")
def login(payload:Login,db:Session=Depends(get_db)):
    user=db.scalar(select(User).where(User.email==payload.email))
    if not user or not verify_password(payload.password,user.password_hash): raise HTTPException(401,"Email or password is incorrect")
    return {"access_token":create_token(user),"token_type":"bearer","user":UserOut.model_validate(user)}
@app.get("/api/auth/me",response_model=UserOut)
def me(user:User=Depends(current_user)): return user

@app.get("/api/roads")
def roads(bbox:str|None=None,classification:str|None=None,search:str|None=None,limit:int=Query(100,ge=1,le=1000),offset:int=Query(0,ge=0),db:Session=Depends(get_db)):
    q=select(Road,func.ST_AsGeoJSON(Road.geometry).label("geojson"))
    if classification: q=q.where(Road.classification==classification)
    if search: q=q.where(Road.name.ilike(f"%{search}%"))
    if bbox:
        try: west,south,east,north=map(float,bbox.split(",")); assert -180<=west<east<=180 and -90<=south<north<=90
        except Exception: raise HTTPException(422,"bbox must be minLon,minLat,maxLon,maxLat")
        q=q.where(func.ST_Intersects(Road.geometry,ST_SetSRID(ST_MakeEnvelope(west,south,east,north),4326)))
    rows=db.execute(q.order_by(Road.id).offset(offset).limit(limit)).all()
    return {"type":"FeatureCollection","features":[{"type":"Feature","id":r.Road.id,"geometry":json.loads(r.geojson),"properties":{**RoadOut.model_validate(r.Road).model_dump(),"name":r.Road.name or "Unnamed road"}} for r in rows],"attribution":"© OpenStreetMap contributors"}
@app.get("/api/roads/nearby")
def nearby(lat:float=Query(ge=-90,le=90),lon:float=Query(ge=-180,le=180),radius_m:int=Query(500,ge=1,le=10000),limit:int=Query(20,ge=1,le=100),db:Session=Depends(get_db)):
    point=func.ST_Transform(ST_SetSRID(ST_Point(lon,lat),4326),32643); geom=func.ST_Transform(Road.geometry,32643)
    rows=db.execute(select(Road,func.ST_Distance(geom,point).label("distance")).where(ST_DWithin(geom,point,radius_m)).order_by("distance").limit(limit)).all()
    return [{**RoadOut.model_validate(r.Road).model_dump(),"distance_m":round(r.distance,1)} for r in rows]
@app.get("/api/roads/{road_id}/projects")
def road_projects(road_id:int,db:Session=Depends(get_db)):
    return db.scalars(select(Project).join(RoadProjectRelationship).where(RoadProjectRelationship.road_id==road_id)).all()
@app.get("/api/roads/{road_id}")
def road_detail(road_id:int,db:Session=Depends(get_db)):
    row=db.execute(select(Road,func.ST_AsGeoJSON(Road.geometry).label("geojson")).where(Road.id==road_id)).first()
    if not row: raise HTTPException(404,"Road not found")
    road=row.Road
    projects=db.scalars(select(Project).join(RoadProjectRelationship).where(RoadProjectRelationship.road_id==road_id)).all()
    return {**RoadOut.model_validate(road).model_dump(),"geometry":json.loads(row.geojson),"projects":[{"id":p.id,"name":p.name,"department":p.department,"status":p.status} for p in projects],"maintenance_history":[]}

@app.get("/api/projects")
def projects(search:str|None=None,department:str|None=None,status:str|None=None,limit:int=Query(100,ge=1,le=500),offset:int=Query(0,ge=0),db:Session=Depends(get_db)):
    q=select(Project)
    if search:q=q.where(Project.name.ilike(f"%{search}%"))
    if department:q=q.where(Project.department==department)
    if status:q=q.where(Project.status==status)
    return db.scalars(q.order_by(Project.id.desc()).offset(offset).limit(limit)).all()
@app.get("/api/projects/{project_id}")
def project_detail(project_id:int,db:Session=Depends(get_db)):
    p=db.get(Project,project_id)
    if not p:raise HTTPException(404,"Project not found")
    return {"id":p.id,"name":p.name,"tender_number":p.tender_number,"department":p.department,"location":p.location,"status":p.status,"official_source_url":p.official_source_url,"is_demo":p.is_demo,"finances":[{"measure":f.measure,"amount":f.amount,"currency":f.currency,"verified":f.verified,"source_url":f.source_url,"document_id":f.source_document_id} for f in p.finances],"documents":[{"id":d.id,"title":d.title,"url":d.url,"verified":d.verified} for d in p.documents],"contractors":[c.contractor.name for c in p.contractor_links]}
@app.get("/api/contractors")
def contractors(db:Session=Depends(get_db)):return db.scalars(select(Contractor).order_by(Contractor.name)).all()
@app.get("/api/dashboard/statistics")
def statistics(db:Session=Depends(get_db)):
    sums={m:db.scalar(select(func.coalesce(func.sum(ProjectFinance.amount),0)).join(Project,Project.id==ProjectFinance.project_id).join(ProjectDocument,ProjectDocument.id==ProjectFinance.source_document_id).where(ProjectFinance.measure==m,ProjectFinance.verified.is_(True),ProjectDocument.verified.is_(True),Project.is_demo.is_(False))) or 0 for m in ("sanctioned","awarded","actual_expenditure")}
    by_status=dict(db.execute(select(Project.status,func.count()).where(Project.is_demo.is_(False)).group_by(Project.status)).all())
    by_department=dict(db.execute(select(Project.department,func.count()).where(Project.is_demo.is_(False)).group_by(Project.department)).all())
    by_year=dict(db.execute(select(extract("year",Project.start_date),func.count()).where(Project.is_demo.is_(False),Project.start_date.is_not(None)).group_by(extract("year",Project.start_date)).order_by(extract("year",Project.start_date))).all())
    return {"roads":db.scalar(select(func.count(Road.id))) or 0,"projects":db.scalar(select(func.count(Project.id)).where(Project.is_demo.is_(False))) or 0,"complaints_open":db.scalar(select(func.count(Complaint.id)).where(Complaint.status.notin_([ComplaintStatus.resolved,ComplaintStatus.rejected]))) or 0,"verified_finance_inr":sums,"methodology":"Verified source document required; demo projects and missing values are excluded. Measures are kept separate.","projects_by_status":by_status,"projects_by_department":by_department,"projects_by_year":by_year}

@app.post("/api/complaints",response_model=ComplaintOut,status_code=201)
def create_complaint(payload:ComplaintCreate,user:User=Depends(current_user),db:Session=Depends(get_db)):
    if payload.road_id and not db.get(Road,payload.road_id):raise HTTPException(404,"Road not found")
    c=Complaint(reference="MA-"+secrets.token_hex(4).upper(),user_id=user.id,**payload.model_dump());db.add(c);db.commit();db.refresh(c);return c
@app.get("/api/complaints",response_model=list[ComplaintOut])
def complaints(user:User=Depends(current_user),db:Session=Depends(get_db)):
    q=select(Complaint)
    if user.role!=UserRole.admin:q=q.where(Complaint.user_id==user.id)
    return db.scalars(q.order_by(Complaint.created_at.desc()).limit(200)).all()
@app.get("/api/complaints/{complaint_id}",response_model=ComplaintOut)
def complaint(complaint_id:int,user:User=Depends(current_user),db:Session=Depends(get_db)):
    c=db.get(Complaint,complaint_id)
    if not c:raise HTTPException(404,"Complaint not found")
    if user.role!=UserRole.admin and c.user_id!=user.id:raise HTTPException(403,"This complaint belongs to another account")
    return c
@app.post("/api/complaints/{complaint_id}/images",status_code=201)
async def complaint_image(complaint_id:int,file:UploadFile=File(...),user:User=Depends(current_user),db:Session=Depends(get_db)):
    c=db.get(Complaint,complaint_id)
    if not c:raise HTTPException(404,"Complaint not found")
    if user.role!=UserRole.admin and c.user_id!=user.id:raise HTTPException(403,"This complaint belongs to another account")
    allowed={"image/jpeg":".jpg","image/png":".png","image/webp":".webp"}
    if file.content_type not in allowed:raise HTTPException(415,"Upload a JPEG, PNG, or WebP image")
    data=await file.read(settings.max_upload_mb*1024*1024+1)
    if len(data)>settings.max_upload_mb*1024*1024:raise HTTPException(413,"Image exceeds upload size limit")
    signatures={"image/jpeg":data.startswith(b"\xff\xd8\xff"),"image/png":data.startswith(b"\x89PNG\r\n\x1a\n"),"image/webp":len(data)>=12 and data[:4]==b"RIFF" and data[8:12]==b"WEBP"}
    if not signatures[file.content_type]:raise HTTPException(422,"Image bytes do not match the declared content type")
    name=uuid4().hex+allowed[file.content_type];path=Path(settings.upload_dir)/name;path.write_bytes(data)
    image=ComplaintImage(complaint_id=c.id,storage_path=name,content_type=file.content_type);db.add(image);db.commit();db.refresh(image);return {"id":image.id}
@app.get("/api/complaints/{complaint_id}/images/{image_id}")
def get_complaint_image(complaint_id:int,image_id:int,user:User=Depends(current_user),db:Session=Depends(get_db)):
    c=db.get(Complaint,complaint_id);image=db.get(ComplaintImage,image_id)
    if not c or not image or image.complaint_id!=c.id:raise HTTPException(404,"Image not found")
    if user.role!=UserRole.admin and c.user_id!=user.id:raise HTTPException(403,"This complaint belongs to another account")
    path=Path(settings.upload_dir)/Path(image.storage_path).name
    if not path.is_file():raise HTTPException(404,"Image file is unavailable")
    return FileResponse(path,media_type=image.content_type)
@app.get("/api/documents/{document_id}")
def get_document(document_id:int,db:Session=Depends(get_db)):
    doc=db.get(ProjectDocument,document_id)
    if not doc:raise HTTPException(404,"Document not found")
    if not doc.storage_path:raise HTTPException(404,"Document is hosted at its recorded source URL")
    path=Path(settings.upload_dir)/Path(doc.storage_path).name
    if not path.is_file():raise HTTPException(404,"Document file is unavailable")
    return FileResponse(path,media_type="application/pdf",filename=Path(path).name)

def audit(db,user,action,entity,entity_id,detail=None):db.add(AuditLog(user_id=user.id,action=action,entity_type=entity,entity_id=entity_id,detail=detail));db.commit()
@app.post("/api/admin/roads",status_code=201)
def admin_road(payload:dict,user:User=Depends(admin_user),db:Session=Depends(get_db)):
    geom=payload.pop("geometry",None)
    if not geom or geom.get("type") not in ("LineString","MultiLineString"):raise HTTPException(422,"Road geometry must be a line")
    if geom["type"]=="LineString":geom={"type":"MultiLineString","coordinates":[geom["coordinates"]]}
    try:
        parsed=shape(geom)
        if parsed.geom_type=="LineString": parsed=MultiLineString([parsed])
        if parsed.is_empty or not parsed.is_valid: raise ValueError("invalid geometry")
    except Exception: raise HTTPException(422,"Invalid road geometry")
    r=Road(**{k:v for k,v in payload.items() if k in {"source_id","name","classification","surface","length_m","source","source_url","license","verified"}},geometry=f"SRID=4326;{parsed.wkt}")
    db.add(r);db.commit();db.refresh(r);audit(db,user,"create","road",r.id);return {"id":r.id}
@app.post("/api/admin/projects",response_model=dict,status_code=201)
def admin_project(payload:ProjectCreate,user:User=Depends(admin_user),db:Session=Depends(get_db)):
    p=Project(**payload.model_dump());db.add(p);db.commit();db.refresh(p);audit(db,user,"create","project",p.id);return {"id":p.id}
@app.patch("/api/admin/projects/{project_id}")
def edit_project(project_id:int,payload:ProjectCreate,user:User=Depends(admin_user),db:Session=Depends(get_db)):
    p=db.get(Project,project_id)
    if not p:raise HTTPException(404,"Project not found")
    for key,value in payload.model_dump().items():setattr(p,key,value)
    db.commit();audit(db,user,"update","project",p.id);return {"id":p.id,"updated":True}
@app.delete("/api/admin/projects/{project_id}",status_code=204)
def delete_project(project_id:int,user:User=Depends(admin_user),db:Session=Depends(get_db)):
    p=db.get(Project,project_id)
    if not p:raise HTTPException(404,"Project not found")
    db.delete(p);db.commit();audit(db,user,"delete","project",project_id)
@app.post("/api/admin/contractors",status_code=201)
def admin_contractor(payload:dict,user:User=Depends(admin_user),db:Session=Depends(get_db)):
    name=str(payload.get("name","")).strip()
    if not name or len(name)>255:raise HTTPException(422,"A contractor name of 1–255 characters is required")
    c=Contractor(name=name,registration_id=payload.get("registration_id"),source_url=payload.get("source_url"));db.add(c);db.commit();db.refresh(c);audit(db,user,"create","contractor",c.id);return {"id":c.id}
@app.post("/api/admin/projects/{project_id}/contractors/{contractor_id}",status_code=201)
def link_contractor(project_id:int,contractor_id:int,user:User=Depends(admin_user),db:Session=Depends(get_db)):
    if not db.get(Project,project_id) or not db.get(Contractor,contractor_id):raise HTTPException(404,"Project or contractor not found")
    link=ProjectContractor(project_id=project_id,contractor_id=contractor_id);db.add(link)
    try:db.commit()
    except Exception:db.rollback();raise HTTPException(409,"This contractor is already linked to the project")
    audit(db,user,"link_contractor","project",project_id);return {"id":link.id}
@app.post("/api/admin/documents",status_code=201)
def admin_document(payload:DocumentCreate,user:User=Depends(admin_user),db:Session=Depends(get_db)):
    if not db.get(Project,payload.project_id):raise HTTPException(404,"Project not found")
    d=ProjectDocument(**payload.model_dump(),uploaded_by=user.id);db.add(d);db.commit();db.refresh(d);audit(db,user,"upload_document","project_document",d.id);return {"id":d.id}
@app.get("/api/admin/documents")
def list_admin_documents(user:User=Depends(admin_user),db:Session=Depends(get_db)):
    return db.scalars(select(ProjectDocument).order_by(ProjectDocument.created_at.desc())).all()
@app.post("/api/admin/documents/{document_id}/verify")
def verify_document(document_id:int,user:User=Depends(admin_user),db:Session=Depends(get_db)):
    d=db.get(ProjectDocument,document_id)
    if not d:raise HTTPException(404,"Document not found")
    d.verified=True;db.add(Verification(entity_type="project_document",entity_id=d.id,status="verified",source_document_id=d.id,reviewer_id=user.id));db.commit();audit(db,user,"verify","project_document",d.id);return {"id":d.id,"verified":True}
@app.post("/api/admin/documents/upload",status_code=201)
async def admin_upload(project_id:int,title:str,file:UploadFile=File(...),user:User=Depends(admin_user),db:Session=Depends(get_db)):
    if not db.get(Project,project_id):raise HTTPException(404,"Project not found")
    if file.content_type!="application/pdf":raise HTTPException(415,"Only PDF documents are accepted")
    data=await file.read(settings.max_upload_mb*1024*1024+1)
    if len(data)>settings.max_upload_mb*1024*1024:raise HTTPException(413,"Document exceeds upload size limit")
    if not data.startswith(b"%PDF-"):raise HTTPException(422,"Invalid PDF file")
    name=uuid4().hex+".pdf";(Path(settings.upload_dir)/name).write_bytes(data)
    d=ProjectDocument(project_id=project_id,title=title,url="pending",storage_path=name,document_type="pdf",uploaded_by=user.id);db.add(d);db.commit();db.refresh(d);d.url=f"/api/documents/{d.id}";db.commit();audit(db,user,"upload_document","project_document",d.id);return {"id":d.id,"url":d.url,"extraction":"Pending administrator review; AI extraction is not configured."}
@app.post("/api/admin/finances",status_code=201)
def admin_finance(payload:FinanceCreate,user:User=Depends(admin_user),db:Session=Depends(get_db)):
    doc=db.get(ProjectDocument,payload.source_document_id)
    if not doc or doc.project_id!=payload.project_id:raise HTTPException(422,"Finance requires a source document attached to this project")
    f=ProjectFinance(**payload.model_dump(),verified=False);db.add(f);db.commit();db.refresh(f);audit(db,user,"create_finance_pending_verification","project_finance",f.id);return {"id":f.id,"verified":False}
@app.get("/api/admin/finances")
def list_admin_finances(user:User=Depends(admin_user),db:Session=Depends(get_db)):
    rows=db.execute(select(ProjectFinance,Project.name,ProjectDocument.title).join(Project,Project.id==ProjectFinance.project_id).outerjoin(ProjectDocument,ProjectDocument.id==ProjectFinance.source_document_id).order_by(ProjectFinance.created_at.desc())).all()
    return [{"id":r.ProjectFinance.id,"project_id":r.ProjectFinance.project_id,"project":r.name,"measure":r.ProjectFinance.measure,"amount":r.ProjectFinance.amount,"verified":r.ProjectFinance.verified,"source_document_id":r.ProjectFinance.source_document_id,"document":r.title} for r in rows]
@app.post("/api/admin/finances/{finance_id}/verify")
def verify_finance(finance_id:int,user:User=Depends(admin_user),db:Session=Depends(get_db)):
    f=db.get(ProjectFinance,finance_id)
    if not f:raise HTTPException(404,"Finance record not found")
    if not f.source_document_id:raise HTTPException(422,"A source document is required before verification")
    source_doc=db.get(ProjectDocument,f.source_document_id)
    if not source_doc or not source_doc.verified:raise HTTPException(422,"The linked source document must be reviewed first")
    f.verified=True;db.add(Verification(entity_type="project_finance",entity_id=f.id,status="verified",source_document_id=f.source_document_id,reviewer_id=user.id));db.commit();audit(db,user,"verify","project_finance",f.id);return {"id":f.id,"verified":True}
@app.patch("/api/admin/complaints/{complaint_id}",response_model=ComplaintOut)
def update_complaint(complaint_id:int,payload:ComplaintPatch,user:User=Depends(admin_user),db:Session=Depends(get_db)):
    c=db.get(Complaint,complaint_id)
    if not c:raise HTTPException(404,"Complaint not found")
    old=c.status.value;c.status=payload.status;db.commit();db.refresh(c);audit(db,user,"status_change","complaint",c.id,f"{old} -> {c.status.value}");return c
@app.get("/api/admin/audit-logs")
def audit_logs(user:User=Depends(admin_user),limit:int=Query(100,ge=1,le=500),db:Session=Depends(get_db)):
    return db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)).all()
