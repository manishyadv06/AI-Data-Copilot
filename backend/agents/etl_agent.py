import json
from backend.agents.state import AgentState
from backend.services.llm_service import llm_service

async def etl_agent_node(state: AgentState) -> AgentState:
    prompt = state.get("input_prompt", "")
    file_meta = state.get("file_metadata")
    
    context = ""
    if file_meta:
        context = f"Uploaded file context: filename={file_meta.get('filename')}, columns={file_meta.get('columns')}\n"
        
    full_prompt = f"{context}Generate an Airflow DAG for the following ETL pipeline request: {prompt}. Return output as JSON with fields: name, yaml_config, code_snippet, explanation, optimization_notes, business_logic, expected_output."
    
    response = await llm_service.generate(
        prompt=full_prompt,
        system_prompt="You are an ETL Agent. Design high-performance ingestion pipelines and clean Airflow DAGs. Return ONLY JSON."
    )
    
    try:
        data = json.loads(response)
    except Exception:
        data = {
            "name": "etl_pipeline",
            "yaml_config": "steps:\n  - step: extraction",
            "code_snippet": response,
            "explanation": "ETL pipeline/Airflow DAG generated based on request.",
            "optimization_notes": "None",
            "business_logic": "Standard ETL ingestion.",
            "expected_output": "Ingested dataset loaded into target tables."
        }
        
    return {
        **state,
        "current_agent": "ETL Agent",
        "generated_output": {
            "name": data.get("name") or "etl_pipeline",
            "yaml_config": data.get("yaml_config") or "steps:\n  - step: extraction",
            "code_snippet": data.get("code_snippet") or response
        },
        "explanation": {
            "why": data.get("explanation"),
            "optimization": data.get("optimization_notes"),
            "business_logic": data.get("business_logic"),
            "expected_output": data.get("expected_output")
        }
    }
