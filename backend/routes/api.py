import os
import time
import shutil
import uuid
import json
import logging
import pandas as pd
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import Optional

from backend.database.connection import get_db
from backend.database import models
from backend.services.redis_service import redis_service
from backend.services.llm_service import llm_service
from backend.agents.supervisor import workflow
from backend.config import settings
from backend.services.auth_service import get_current_user
from backend.services.metrics import AGENT_EXECUTION_TIME, AGENT_RUNS_TOTAL
from backend.version import APP_NAME, VERSION

logger = logging.getLogger("backend.routes.api")

router = APIRouter()
SUPPORTED_UPLOAD_EXTENSIONS = [".csv", ".xlsx", ".xls", ".parquet"]
MAX_FILE_SIZE = 50 * 1024 * 1024

# Helper to ensure uploads folder exists
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

def _save_uploaded_file(file: UploadFile, db: Session, current_user: models.User):
    filename = file.filename
    file_id = str(uuid.uuid4())
    ext = os.path.splitext(filename)[1].lower()
    
    if ext not in SUPPORTED_UPLOAD_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only CSV, Excel, and Parquet files are supported.")
        
    # Security Check: Limit upload size to 50MB max
    try:
        file.file.seek(0, 2)
        size = file.file.tell()
        file.file.seek(0)
        if size > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail=f"File size exceeds the maximum limit of {MAX_FILE_SIZE / (1024 * 1024)}MB.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Unable to validate file size: {str(e)}")

    target_path = os.path.join(settings.UPLOAD_DIR, f"{file_id}{ext}")

    with open(target_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    file_size = os.path.getsize(target_path)
    
    # Extract metadata using Pandas
    metadata = {}
    try:
        if ext == ".csv":
            df = pd.read_csv(target_path, nrows=5)
        elif ext in [".xls", ".xlsx"]:
            df = pd.read_excel(target_path, nrows=5)
        elif ext == ".parquet":
            df = pd.read_parquet(target_path)
            df = df.head(5)
            
        metadata = {
            "columns": list(df.columns),
            "column_types": {col: str(df[col].dtype) for col in df.columns},
            "shape": [int(df.shape[0]), int(df.shape[1])]
        }
    except Exception as e:
        metadata = {"error": f"Failed to extract schema: {str(e)}"}

    # Save to db
    db_file = models.UploadedFile(
        user_id=current_user.id,
        filename=filename,
        file_path=target_path,
        file_size=file_size,
        file_type=ext[1:],
        raw_metadata=metadata
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)

    logger.info(f"File uploaded: {filename} by user {current_user.username}")
    
    return {
        "id": db_file.id,
        "filename": db_file.filename,
        "size": db_file.file_size,
        "type": db_file.file_type,
        "metadata": db_file.raw_metadata
    }

@router.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """Public endpoint — no auth required."""
    db_healthy = False
    try:
        db.execute(text("SELECT 1"))
        db_healthy = True
    except Exception:
        db_healthy = False
        
    redis_healthy = redis_service.is_healthy()

    llm_healthy = await llm_service.is_healthy()
    
    return {
        "status": "healthy" if db_healthy and redis_healthy else "unstable",
        "llm_provider": llm_service.provider,
        "services": {
            "database": "connected" if db_healthy else "disconnected",
            "redis": "connected" if redis_healthy else "disconnected",
            "groq": "connected" if llm_healthy else "disconnected"
        }
    }

@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return _save_uploaded_file(file, db, current_user)

@router.post("/upload/multiple")
async def upload_files(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if not files:
        raise HTTPException(status_code=400, detail="At least one file is required.")

    uploaded_files = [_save_uploaded_file(file, db, current_user) for file in files]
    return {"files": uploaded_files, "count": len(uploaded_files)}

@router.post("/chat")
async def chat(
    message: str = Form(...),
    session_id: Optional[str] = Form(None),
    file_id: Optional[int] = Form(None),
    agent_type: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # Unwrap FastAPI Form defaults if called directly as a Python function
    if session_id is not None and not isinstance(session_id, str):
        session_id = None
    if file_id is not None and not isinstance(file_id, int):
        file_id = None
    if agent_type is not None and not isinstance(agent_type, str):
        agent_type = None

    if not session_id:
        session_id = str(uuid.uuid4())
        # Ensure session in db
        chat_sess = models.ChatSession(id=session_id, user_id=current_user.id, title=message[:40] + "...")
        db.add(chat_sess)
        db.commit()

    
    file_meta = None
    if file_id:
        db_file = db.query(models.UploadedFile).filter(models.UploadedFile.id == file_id).first()
        if db_file:
            file_meta = {
                "id": db_file.id,
                "filename": db_file.filename,
                "file_path": db_file.file_path,
                "file_type": db_file.file_type,
                "columns": db_file.raw_metadata.get("columns", []) if db_file.raw_metadata else []
            }
            
    # Initialize LangGraph State
    initial_state = {
        "messages": [{"role": "user", "content": message}],
        "next_agent": agent_type,
        "input_prompt": message,
        "file_metadata": file_meta,
        "generated_output": None,
        "explanation": None
    }
    
    # Execute workflow
    start_time = time.time()
    result = await workflow.ainvoke(initial_state)
    elapsed = time.time() - start_time
    
    agent_type_val = result.get("current_agent", "Supervisor")
    AGENT_EXECUTION_TIME.labels(agent_type=agent_type_val).observe(elapsed)
    AGENT_RUNS_TOTAL.labels(agent_type=agent_type_val).inc()
    
    # Store Agent Run Log
    db_run = models.AgentRun(
        session_id=session_id,
        user_id=current_user.id,
        agent_type=result.get("current_agent", "Supervisor"),
        inputs={"prompt": message, "file_id": file_id},
        outputs=result.get("generated_output")
    )
    db.add(db_run)
    db.commit()
    db.refresh(db_run)

    logger.info(f"Agent run completed: {db_run.agent_type} (run_id={db_run.id}) by user {current_user.username}")
    
    # Cache session in Redis
    redis_service.set(f"session:{session_id}", {
        "messages": result.get("messages", []) + [{"role": "assistant", "content": "Task completed."}],
        "last_agent": result.get("current_agent")
    })
    
    # Parse output based on active agent to save specialized tables
    curr_agent = result.get("current_agent")
    out = result.get("generated_output", {})
    exp = result.get("explanation", {})
    
    if curr_agent == "SQL Agent":
        sql_art = models.GeneratedSQL(
            run_id=db_run.id,
            user_id=current_user.id,
            prompt=message,
            sql_query=out.get("sql_query", ""),
            explanation=exp.get("why"),
            optimization_notes=exp.get("optimization")
        )
        db.add(sql_art)
        db.commit()
        
    elif curr_agent == "ETL Agent":
        etl_art = models.GeneratedPipeline(
            run_id=db_run.id,
            user_id=current_user.id,
            name=out.get("name", "etl_pipeline"),
            yaml_config=out.get("yaml_config"),
            code_snippet=out.get("code_snippet", ""),
            explanation=exp.get("why")
        )
        db.add(etl_art)
        db.commit()
        
    elif curr_agent == "Data Modeling Agent":
        model_art = models.GeneratedModel(
            run_id=db_run.id,
            user_id=current_user.id,
            schema_type=out.get("schema_type", "Star"),
            model_definition_json=out.get("model_definition_json", {}),
            mermaid_code=out.get("mermaid_code"),
            explanation=exp.get("why")
        )
        db.add(model_art)
        db.commit()
        
    elif curr_agent == "Data Quality Agent":
        q_art = models.QualityReport(
            run_id=db_run.id,
            user_id=current_user.id,
            rules_json=out.get("rules_json", {}),
            violations_json=out.get("violations_json"),
            explanation=exp.get("why")
        )
        db.add(q_art)
        db.commit()
        
    elif curr_agent == "Data Profiling Agent":
        prof_art = models.ProfilingReport(
            run_id=db_run.id,
            user_id=current_user.id,
            file_id=file_id,
            columns_json=out.get("columns_json", {}),
            stats_json=out.get("stats_json", {}),
            explanation=exp.get("why")
        )
        db.add(prof_art)
        db.commit()
        
    elif curr_agent == "dbt Agent":
        dbt_art = models.GeneratedDBT(
            run_id=db_run.id,
            user_id=current_user.id,
            model_name=out.get("model_name", "stg_model"),
            model_sql=out.get("model_sql", ""),
            source_yml=out.get("source_yml"),
            test_yml=out.get("test_yml"),
            docs_md=out.get("docs_md"),
            explanation=exp.get("why")
        )
        db.add(dbt_art)
        db.commit()
        
    elif curr_agent == "Metadata Agent":
        meta_art = models.MetadataCatalog(
            run_id=db_run.id,
            user_id=current_user.id,
            file_id=file_id,
            dictionary_json=out.get("dictionary_json", {}),
            definitions_json=out.get("definitions_json"),
            lineage_json=out.get("lineage_json"),
            lineage_mermaid=out.get("lineage_mermaid"),
            explanation=exp.get("why")
        )
        db.add(meta_art)
        db.commit()
        
    return {
        "session_id": session_id,
        "run_id": db_run.id,
        "agent": curr_agent,
        "output": out,
        "explanation": exp
    }

# Specialized endpoints invoking routing under the hood
@router.post("/sql/generate")
async def sql_generate(prompt: str = Form(...), session_id: Optional[str] = Form(None), db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return await chat(message=prompt, session_id=session_id, agent_type="sql", db=db, current_user=current_user)

@router.post("/etl/generate")
async def etl_generate(prompt: str = Form(...), session_id: Optional[str] = Form(None), db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return await chat(message=prompt, session_id=session_id, agent_type="etl", db=db, current_user=current_user)

@router.post("/model/generate")
async def model_generate(prompt: str = Form(...), session_id: Optional[str] = Form(None), db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return await chat(message=prompt, session_id=session_id, agent_type="modeling", db=db, current_user=current_user)

@router.post("/quality/check")
async def quality_check(prompt: str = Form(...), session_id: Optional[str] = Form(None), db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return await chat(message=prompt, session_id=session_id, agent_type="quality", db=db, current_user=current_user)

@router.post("/profile/file")
async def profile_file(file_id: int = Form(...), prompt: str = Form("Profile this dataset"), session_id: Optional[str] = Form(None), db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return await chat(message=prompt, session_id=session_id, file_id=file_id, agent_type="profiling", db=db, current_user=current_user)

@router.post("/dbt/generate")
async def dbt_generate(prompt: str = Form(...), session_id: Optional[str] = Form(None), db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return await chat(message=prompt, session_id=session_id, agent_type="dbt", db=db, current_user=current_user)

@router.post("/metadata/generate")
async def metadata_generate(prompt: str = Form(...), file_id: Optional[int] = Form(None), session_id: Optional[str] = Form(None), db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return await chat(message=prompt, session_id=session_id, file_id=file_id, agent_type="metadata", db=db, current_user=current_user)

@router.post("/docs/generate")
async def docs_generate(
    run_id: int = Form(...),
    doc_type: str = Form("technical"),
    doc_format: str = Form("markdown"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    db_run = db.query(models.AgentRun).filter(models.AgentRun.id == run_id).first()
    if not db_run:
        raise HTTPException(status_code=404, detail="Agent run not found.")
        
    # Standard template rendering using generated outputs
    output_str = json.dumps(db_run.outputs, indent=2)
    doc_content = f"""# {doc_type.capitalize()} Documentation
Generated by AI Data Pilot for Run {run_id} ({db_run.agent_type}).

## Content Overview
This artifact contains details about the generated code and pipelines.

## Output Payload
```json
{output_str}
```

## Compliance & Governance
Approved for analytical pipeline integration.
"""
    
    # Save to generated_documentation
    db_doc = models.GeneratedDocumentation(
        run_id=run_id,
        user_id=current_user.id,
        doc_type=doc_type,
        content=doc_content,
        doc_format=doc_format
    )
    db.add(db_doc)
    db.commit()
    db.refresh(db_doc)
    
    return {
        "id": db_doc.id,
        "run_id": db_doc.run_id,
        "doc_type": db_doc.doc_type,
        "content": db_doc.content,
        "doc_format": db_doc.doc_format
    }

@router.get("/history")
async def get_history(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Admin sees all records, regular users see only their own."""
    query = db.query(models.AgentRun)

    if current_user.role != "admin":
        query = query.filter(models.AgentRun.user_id == current_user.id)

    runs = query.order_by(models.AgentRun.created_at.desc()).limit(20).all()
    
    history_list = []
    for r in runs:
        history_list.append({
            "id": r.id,
            "session_id": r.session_id,
            "agent": r.agent_type,
            "created_at": r.created_at.isoformat(),
            "inputs": r.inputs,
            "outputs": r.outputs
        })
    return history_list

@router.get("/version")
async def get_version():
    return {
        "app": APP_NAME,
        "version": VERSION
    }
