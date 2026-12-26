import os, subprocess
from datetime import datetime, timezone
from bson import ObjectId
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .estimator import estimate

app=FastAPI(title="CloudWise API",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in os.getenv("CORS_ORIGINS","*").split(",")],allow_methods=["*"],allow_headers=["*"])
client=db=None
try:
    from pymongo import MongoClient
    if os.getenv("MONGODB_URI"):
        client=MongoClient(os.environ["MONGODB_URI"],serverSelectionTimeoutMS=2500)
        db=client[os.getenv("MONGODB_DATABASE","cloudwise")]
except Exception:
    db=None

class Workload(BaseModel):
    name: str = Field(default="My scenario",max_length=100)
    users: int = Field(ge=1)
    traffic_curve: list[float]
    storage_gb: float = Field(ge=0)
    data_out_gb: float = Field(ge=0)
    os_control_needed: bool
    data_stays_on_campus: bool

@app.get("/health")
def health():
    sha=os.getenv("RENDER_GIT_COMMIT") or os.getenv("GIT_COMMIT")
    if not sha or not (7 <= len(sha) <= 40) or not all(c in "0123456789abcdefABCDEF" for c in sha):
        try: sha=subprocess.check_output(["git","rev-parse","--short","HEAD"],stderr=subprocess.DEVNULL,text=True).strip()
        except Exception: sha="development"
    return {"roll_no":"2500320101217","problem":2,"commit":sha[:7]}

@app.post("/api/estimate")
def api_estimate(w:Workload):
    try:return estimate(w.model_dump())
    except ValueError as e:raise HTTPException(422,str(e))

@app.post("/api/scenarios",status_code=201)
def save_scenario(w:Workload):
    if db is None: raise HTTPException(503,"Scenario storage is unavailable. Configure MONGODB_URI to enable cloud saving.")
    doc={"name":w.name,"workload":w.model_dump(),"estimate":estimate(w.model_dump()),"created_at":datetime.now(timezone.utc)}
    result=db.scenarios.insert_one(doc)
    return {"id":str(result.inserted_id),"url":f"/scenario/{result.inserted_id}","name":w.name}

@app.get("/api/scenarios")
def list_scenarios():
    if db is None: raise HTTPException(503,"Scenario storage is unavailable. Configure MONGODB_URI to enable cloud saving.")
    return [{"id":str(d["_id"]),"name":d["name"],"workload":d["workload"],"created_at":d["created_at"].isoformat()} for d in db.scenarios.find({}, {"estimate":0}).sort("created_at",-1).limit(100)]

@app.get("/api/scenarios/{scenario_id}")
def get_scenario(scenario_id:str):
    if db is None: raise HTTPException(503,"Scenario storage is unavailable. Configure MONGODB_URI to enable cloud saving.")
    if not ObjectId.is_valid(scenario_id): raise HTTPException(404,"Scenario not found")
    d=db.scenarios.find_one({"_id":ObjectId(scenario_id)})
    if not d: raise HTTPException(404,"Scenario not found")
    return {"id":scenario_id,"name":d["name"],"workload":d["workload"],"estimate":d["estimate"]}
