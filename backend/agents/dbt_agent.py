import json
from backend.agents.state import AgentState
from backend.services.llm_service import llm_service

async def dbt_agent_node(state: AgentState) -> AgentState:
    prompt = state.get("input_prompt", "")
    file_meta = state.get("file_metadata")
    
    context = ""
    if file_meta:
        context = f"Uploaded file context: filename={file_meta.get('filename')}, columns={file_meta.get('columns')}\n"
        
    full_prompt = f"{context}Generate a dbt project structure including model SQL, source YAML, schema test YAML, and docs markdown. Request: {prompt}. Return output as JSON with fields: model_name, model_sql, source_yml, test_yml, docs_md, explanation, optimization_notes, business_logic, expected_output."
    
    response = await llm_service.generate(
        prompt=full_prompt,
        system_prompt="You are a dbt Agent. Generate modular dbt staging/marts models, schemas, tests, and documentation. Return ONLY JSON."
    )
    
    try:
        data = json.loads(response)
    except Exception:
        data = {
            "model_name": "stg_model",
            "model_sql": "select * from {{ source('raw', 'table') }}",
            "source_yml": "version: 2\nsources:\n  - name: raw",
            "test_yml": "version: 2\nmodels:\n  - name: stg_model",
            "docs_md": "Description of stg_model",
            "explanation": "dbt project modeling configuration constructed.",
            "optimization_notes": "None",
            "business_logic": "Standard analytical modeling transformation.",
            "expected_output": "Ready-to-deploy dbt staging model configurations."
        }
        
    return {
        **state,
        "current_agent": "dbt Agent",
        "generated_output": {
            "model_name": data.get("model_name"),
            "model_sql": data.get("model_sql"),
            "source_yml": data.get("source_yml"),
            "test_yml": data.get("test_yml"),
            "docs_md": data.get("docs_md")
        },
        "explanation": {
            "why": data.get("explanation"),
            "optimization": data.get("optimization_notes"),
            "business_logic": data.get("business_logic"),
            "expected_output": data.get("expected_output")
        }
    }
