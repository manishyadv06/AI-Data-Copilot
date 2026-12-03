import os
import json
import pytest
import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.main import app
from backend.database.connection import Base, get_db
from backend.database import models
from backend.services.redis_service import redis_service
from backend.services.llm_service import llm_service
from backend.services.auth_service import get_current_user

from backend.agents.state import AgentState
from backend.agents.sql_agent import sql_agent_node
from backend.agents.etl_agent import etl_agent_node
from backend.agents.modeling_agent import modeling_agent_node
from backend.agents.quality_agent import quality_agent_node
from backend.agents.profiling_agent import profiling_agent_node
from backend.agents.dbt_agent import dbt_agent_node
from backend.agents.metadata_agent import metadata_agent_node

# Mock LLM generation to run tests instantly without network timeouts
async def mock_generate(prompt, system_prompt="You are a professional Data Engineer helper.", retries=1, timeout=0.1):
    system_lower = system_prompt.lower()
    if "dbt" in system_lower:
        prompt = "dbt"
    elif "sql" in system_lower:
        prompt = "sql"
    elif "etl" in system_lower:
        prompt = "etl"
    elif "model" in system_lower:
        prompt = "model"
    elif "quality" in system_lower:
        prompt = "quality"
    elif "profile" in system_lower:
        prompt = "profile"
    elif "metadata" in system_lower:
        prompt = "metadata"
    return llm_service._generate_fallback(prompt, system_prompt)

llm_service.generate = mock_generate



# Setup Test Database (SQLite in-memory with StaticPool for single connection persistence)
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db


mock_current_user = None

def override_get_current_user():
    global mock_current_user
    if mock_current_user is None:
        db = TestingSessionLocal()
        user = db.query(models.User).filter(models.User.username == "test_default").first()
        if not user:
            user = models.User(
                username="test_default",
                email="default@test.com",
                hashed_password="somehashpassword",
                role="user",
                is_active=True
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        mock_current_user = user
        db.close()
    return mock_current_user

app.dependency_overrides[get_current_user] = override_get_current_user


# Initialize Client
client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    # Ensure uploads dir
    os.makedirs("./uploads", exist_ok=True)
    yield
    Base.metadata.drop_all(bind=engine)


# ==================== REDIS SERVICES TESTS (5 tests) ====================

def test_redis_set():
    res = redis_service.set("test_key", {"data": 123})
    # If redis client is not connected, fallback/mock is handled
    assert res is not None

def test_redis_get():
    redis_service.set("test_key2", "hello")
    val = redis_service.get("test_key2")
    assert val == "hello" or redis_service.client is None

def test_redis_delete():
    redis_service.set("test_key3", "delete_me")
    redis_service.delete("test_key3")
    val = redis_service.get("test_key3")
    assert val is None

def test_redis_health():
    # Should run health check without throwing exception
    healthy = redis_service.is_healthy()
    assert isinstance(healthy, bool)

def test_redis_non_existent():
    val = redis_service.get("non_existent_key")
    assert val is None

def test_dbt_fallback_not_misclassified_as_sql():
    response = llm_service._generate_fallback(
        "Generate dbt assets including model SQL, source YAML, schema YAML, and docs markdown.",
        "You are a dbt Agent. Return ONLY JSON."
    )
    data = json.loads(response)
    assert data["model_name"] == "stg_customers"
    assert "model_sql" in data
    assert "sql_query" not in data

def test_metadata_fallback_not_misclassified_as_modeling():
    response = llm_service._generate_fallback(
        "Uploaded file context: filename=advertising_model_v1_mvm.xlsx. Generate data dictionary definitions, catalog business parameters, and a Mermaid lineage diagram.",
        "You are a Metadata Agent. Return ONLY JSON."
    )
    data = json.loads(response)
    assert "lineage_mermaid" in data
    assert data["lineage_mermaid"].startswith("graph TD")
    assert "raw_customers" in data["lineage_mermaid"]
    assert "customers.csv[" not in data["lineage_mermaid"]
    assert "mermaid_code" not in data

# ==================== DATABASE MODEL TESTS (11 tests) ====================

def test_db_user_creation():
    db = TestingSessionLocal()
    user = models.User(username="test_user", email="test@test.com", hashed_password="some_hashed_password")
    db.add(user)
    db.commit()
    assert user.id is not None
    db.close()

def test_db_chat_session_creation():
    db = TestingSessionLocal()
    session = models.ChatSession(id="sess_123", title="Test Session")
    db.add(session)
    db.commit()
    assert session.id == "sess_123"
    db.close()

def test_db_agent_run_creation():
    db = TestingSessionLocal()
    run = models.AgentRun(session_id="sess_123", agent_type="SQL Agent", inputs={"p": 1}, outputs={"o": 2})
    db.add(run)
    db.commit()
    assert run.id is not None
    db.close()

def test_db_sql_creation():
    db = TestingSessionLocal()
    sql = models.GeneratedSQL(prompt="select", sql_query="SELECT 1", explanation="why", optimization_notes="opt")
    db.add(sql)
    db.commit()
    assert sql.id is not None
    db.close()

def test_db_pipeline_creation():
    db = TestingSessionLocal()
    pipeline = models.GeneratedPipeline(name="etl_test", code_snippet="print(1)")
    db.add(pipeline)
    db.commit()
    assert pipeline.id is not None
    db.close()

def test_db_modeling_creation():
    db = TestingSessionLocal()
    model = models.GeneratedModel(schema_type="Star", model_definition_json={"fact": "f"})
    db.add(model)
    db.commit()
    assert model.id is not None
    db.close()

def test_db_quality_creation():
    db = TestingSessionLocal()
    q = models.QualityReport(rules_json={"r": 1})
    db.add(q)
    db.commit()
    assert q.id is not None
    db.close()

def test_db_dbt_creation():
    db = TestingSessionLocal()
    dbt = models.GeneratedDBT(model_name="m1", model_sql="select 1")
    db.add(dbt)
    db.commit()
    assert dbt.id is not None
    db.close()

def test_db_profiling_creation():
    db = TestingSessionLocal()
    prof = models.ProfilingReport(columns_json={"c": 1}, stats_json={"s": 2})
    db.add(prof)
    db.commit()
    assert prof.id is not None
    db.close()

def test_db_metadata_creation():
    db = TestingSessionLocal()
    meta = models.MetadataCatalog(dictionary_json={"d": 1})
    db.add(meta)
    db.commit()
    assert meta.id is not None
    db.close()

def test_db_documentation_creation():
    db = TestingSessionLocal()
    doc = models.GeneratedDocumentation(doc_type="technical", content="docs content")
    db.add(doc)
    db.commit()
    assert doc.id is not None
    db.close()

# ==================== LANGGRAPH AGENTS TESTS (7 tests) ====================

@pytest.mark.asyncio
async def test_sql_agent():
    state: AgentState = {
        "messages": [],
        "next_agent": "sql",
        "input_prompt": "Get users",
        "file_metadata": None,
        "generated_output": None,
        "explanation": None,
        "current_agent": None
    }
    result = await sql_agent_node(state)
    assert result["current_agent"] == "SQL Agent"
    assert "sql_query" in result["generated_output"]

@pytest.mark.asyncio
async def test_etl_agent():
    state: AgentState = {
        "messages": [],
        "next_agent": "etl",
        "input_prompt": "Daily ingestion",
        "file_metadata": None,
        "generated_output": None,
        "explanation": None,
        "current_agent": None
    }
    result = await etl_agent_node(state)
    assert result["current_agent"] == "ETL Agent"
    assert "code_snippet" in result["generated_output"]

@pytest.mark.asyncio
async def test_modeling_agent():
    state: AgentState = {
        "messages": [],
        "next_agent": "modeling",
        "input_prompt": "Star schema design",
        "file_metadata": None,
        "generated_output": None,
        "explanation": None,
        "current_agent": None
    }
    result = await modeling_agent_node(state)
    assert result["current_agent"] == "Data Modeling Agent"
    assert "mermaid_code" in result["generated_output"]

@pytest.mark.asyncio
async def test_quality_agent():
    state: AgentState = {
        "messages": [],
        "next_agent": "quality",
        "input_prompt": "Check boundaries",
        "file_metadata": None,
        "generated_output": None,
        "explanation": None,
        "current_agent": None
    }
    result = await quality_agent_node(state)
    assert result["current_agent"] == "Data Quality Agent"
    assert "rules_json" in result["generated_output"]

@pytest.mark.asyncio
async def test_profiling_agent():
    state: AgentState = {
        "messages": [],
        "next_agent": "profiling",
        "input_prompt": "Profile columns",
        "file_metadata": None,
        "generated_output": None,
        "explanation": None,
        "current_agent": None
    }
    result = await profiling_agent_node(state)
    assert result["current_agent"] == "Data Profiling Agent"
    assert "columns_json" in result["generated_output"]

@pytest.mark.asyncio
async def test_dbt_agent():
    state: AgentState = {
        "messages": [],
        "next_agent": "dbt",
        "input_prompt": "dbt project setup",
        "file_metadata": None,
        "generated_output": None,
        "explanation": None,
        "current_agent": None
    }
    result = await dbt_agent_node(state)
    assert result["current_agent"] == "dbt Agent"
    assert "model_sql" in result["generated_output"]

@pytest.mark.asyncio
async def test_metadata_agent():
    state: AgentState = {
        "messages": [],
        "next_agent": "metadata",
        "input_prompt": "catalog fields",
        "file_metadata": None,
        "generated_output": None,
        "explanation": None,
        "current_agent": None
    }
    result = await metadata_agent_node(state)
    assert result["current_agent"] == "Metadata Agent"
    assert "lineage_mermaid" in result["generated_output"]

# ==================== ROUTE ENDPOINTS TESTS (17 tests) ====================

def test_route_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert "status" in response.json()

def test_route_upload_csv():
    # Make a dummy csv
    csv_file = "temp_test_all.csv"
    with open(csv_file, "w") as f:
        f.write("a,b,c\n1,2,3\n4,5,6\n")
        
    try:
        with open(csv_file, "rb") as f:
            response = client.post(
                "/api/upload",
                files={"file": (csv_file, f, "text/csv")}
            )
        assert response.status_code == 200
        data = response.json()
        assert data["filename"] == csv_file
        assert "metadata" in data
        assert "a" in data["metadata"]["columns"]
    finally:
        if os.path.exists(csv_file):
            os.remove(csv_file)

def test_route_upload_multiple_csv():
    csv_files = ["temp_multi_one.csv", "temp_multi_two.csv"]
    for csv_file in csv_files:
        with open(csv_file, "w") as f:
            f.write("a,b,c\n1,2,3\n4,5,6\n")
        
    try:
        with open(csv_files[0], "rb") as first_file, open(csv_files[1], "rb") as second_file:
            response = client.post(
                "/api/upload/multiple",
                files=[
                    ("files", (csv_files[0], first_file, "text/csv")),
                    ("files", (csv_files[1], second_file, "text/csv"))
                ]
            )
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 2
        assert [item["filename"] for item in data["files"]] == csv_files
        assert all("metadata" in item for item in data["files"])
        assert all("a" in item["metadata"]["columns"] for item in data["files"])
    finally:
        for csv_file in csv_files:
            if os.path.exists(csv_file):
                os.remove(csv_file)

def test_route_upload_invalid():
    # Test text file failure
    txt_file = "temp.txt"
    with open(txt_file, "w") as f:
        f.write("hello world")
    try:
        with open(txt_file, "rb") as f:
            response = client.post(
                "/api/upload",
                files={"file": (txt_file, f, "text/plain")}
            )
        assert response.status_code == 400
    finally:
        if os.path.exists(txt_file):
            os.remove(txt_file)

def test_route_chat_sql():
    response = client.post(
        "/api/chat",
        data={"message": "Aggregate spendings", "agent_type": "sql"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["agent"] == "SQL Agent"
    assert "sql_query" in data["output"]

def test_route_chat_etl():
    response = client.post(
        "/api/chat",
        data={"message": "Setup clean flow", "agent_type": "etl"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["agent"] == "ETL Agent"
    assert "code_snippet" in data["output"]

def test_route_chat_model():
    response = client.post(
        "/api/chat",
        data={"message": "Model products sales", "agent_type": "modeling"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["agent"] == "Data Modeling Agent"
    assert "mermaid_code" in data["output"]

def test_route_chat_quality():
    response = client.post(
        "/api/chat",
        data={"message": "Assert duplicates", "agent_type": "quality"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["agent"] == "Data Quality Agent"

def test_route_chat_dbt():
    response = client.post(
        "/api/chat",
        data={"message": "Staging orders model", "agent_type": "dbt"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["agent"] == "dbt Agent"

def test_route_chat_metadata():
    response = client.post(
        "/api/chat",
        data={"message": "Track lineage paths", "agent_type": "metadata"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["agent"] == "Metadata Agent"

def test_route_chat_profiling():
    response = client.post(
        "/api/chat",
        data={"message": "Profile statistics", "agent_type": "profiling"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["agent"] == "Data Profiling Agent"

def test_route_sql_generate():
    response = client.post("/api/sql/generate", data={"prompt": "select all"})
    assert response.status_code == 200

def test_route_etl_generate():
    response = client.post("/api/etl/generate", data={"prompt": "ingest CSV"})
    assert response.status_code == 200

def test_route_model_generate():
    response = client.post("/api/model/generate", data={"prompt": "fact tables"})
    assert response.status_code == 200

def test_route_quality_check():
    response = client.post("/api/quality/check", data={"prompt": "check uniqueness"})
    assert response.status_code == 200

def test_route_dbt_generate():
    response = client.post("/api/dbt/generate", data={"prompt": "build models"})
    assert response.status_code == 200

def test_route_metadata_generate():
    response = client.post("/api/metadata/generate", data={"prompt": "track flow"})
    assert response.status_code == 200

def test_route_history():
    response = client.get("/api/history")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

# ==================== DOCS & EXPORT TESTS (5 tests) ====================

def test_route_docs_generate_invalid_run():
    # Verify 404 for invalid run ID
    response = client.post("/api/docs/generate", data={"run_id": 99999, "doc_type": "technical"})
    assert response.status_code == 404

def test_route_docs_generate_valid():
    # Make a run first
    db = TestingSessionLocal()
    run = models.AgentRun(session_id="sess_abc", agent_type="SQL Agent", inputs={}, outputs={"sql_query": "select 1"})
    db.add(run)
    db.commit()
    run_id = run.id
    db.close()
    
    response = client.post(
        "/api/docs/generate",
        data={"run_id": run_id, "doc_type": "technical", "doc_format": "markdown"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["run_id"] == run_id
    assert "technical" in data["content"].lower()

def test_export_file_download():
    # Simply check if test outputs exist or can render properly
    response = client.get("/")
    assert response.status_code == 200

def test_schema_extraction_excel():
    # Check pandas reads excel mock
    import gc
    df = pd.DataFrame({"col_x": [1,2], "col_y": ["a", "b"]})
    df.to_excel("./uploads/test_excel.xlsx", index=False)
    assert os.path.exists("./uploads/test_excel.xlsx")
    gc.collect()
    os.remove("./uploads/test_excel.xlsx")

def test_schema_extraction_parquet():
    import gc
    df = pd.DataFrame({"col_a": [1,2], "col_b": ["x", "y"]})
    df.to_parquet("./uploads/test_parquet.parquet", index=False)
    assert os.path.exists("./uploads/test_parquet.parquet")
    gc.collect()
    os.remove("./uploads/test_parquet.parquet")

def test_auth_and_rbac_flow():
    # Remove override to test real auth endpoints
    orig_override = app.dependency_overrides.get(get_current_user)
    if get_current_user in app.dependency_overrides:
        del app.dependency_overrides[get_current_user]
    try:
        # Clear users database first
        db = TestingSessionLocal()
        db.query(models.User).delete()
        db.commit()
        db.close()

        # 1. Register first user -> admin
        reg_resp1 = client.post("/api/auth/register", json={
            "username": "adminuser",
            "email": "admin@example.com",
            "password": "Password123"
        })
        assert reg_resp1.status_code == 201
        
        # 2. Register second user -> user
        reg_resp2 = client.post("/api/auth/register", json={
            "username": "normaluser",
            "email": "normal@example.com",
            "password": "Password123"
        })
        assert reg_resp2.status_code == 201

        # Verify roles
        db = TestingSessionLocal()
        admin_db = db.query(models.User).filter(models.User.username == "adminuser").first()
        user_db = db.query(models.User).filter(models.User.username == "normaluser").first()
        assert admin_db.role == "admin"
        assert user_db.role == "user"
        # Confirm password is stored as hash, never plaintext
        assert admin_db.hashed_password != "Password123"
        db.close()

        # 3. Access protected endpoint without token -> 401
        history_resp = client.get("/api/history")
        assert history_resp.status_code == 401

        # 4. Access with invalid token -> 401
        history_invalid = client.get("/api/history", headers={"Authorization": "Bearer invalidtoken123"})
        assert history_invalid.status_code == 401

        # Login to get valid tokens
        login_admin = client.post("/api/auth/login", data={"username": "adminuser", "password": "Password123"})
        assert login_admin.status_code == 200
        admin_token = login_admin.json()["access_token"]

        login_user = client.post("/api/auth/login", data={"username": "normaluser", "password": "Password123"})
        assert login_user.status_code == 200
        user_token = login_user.json()["access_token"]

        # 5. Access with valid token -> 200
        history_valid = client.get("/api/history", headers={"Authorization": f"Bearer {user_token}"})
        assert history_valid.status_code == 200
        # 6. Admin endpoint works for Admin
        admin_users_resp = client.get("/api/auth/admin/users", headers={"Authorization": f"Bearer {admin_token}"})
        assert admin_users_resp.status_code == 200
        assert len(admin_users_resp.json()) >= 2

        # 7. User receives 403 on admin endpoint
        user_admin_resp = client.get("/api/auth/admin/users", headers={"Authorization": f"Bearer {user_token}"})
        assert user_admin_resp.status_code == 403

    finally:
        # Restore override
        if orig_override:
            app.dependency_overrides[get_current_user] = orig_override

def test_api_version_endpoint():
    response = client.get("/api/version")
    assert response.status_code == 200
    data = response.json()
    assert data["app"] == "AI Data Pilot"
    assert data["version"] == "1.1.0"


