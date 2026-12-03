import json
from backend.agents.state import AgentState
from backend.services.llm_service import llm_service

async def modeling_agent_node(state: AgentState) -> AgentState:
    prompt = state.get("input_prompt", "")
    file_meta = state.get("file_metadata")
    
    context = ""
    if file_meta:
        context = f"Uploaded file context: filename={file_meta.get('filename')}, columns={file_meta.get('columns')}\n"
        
    full_prompt = f"{context}Design a data warehouse schema (star/snowflake schema) and generate Mermaid ER diagram code. Request: {prompt}. Return output as JSON with fields: schema_type, model_definition_json, mermaid_code, explanation, optimization_notes, business_logic, expected_output."
    
    response = await llm_service.generate(
        prompt=full_prompt,
        system_prompt="You are a Data Modeling Agent. Create optimal relational/dimensional models. Return ONLY JSON."
    )
    
    try:
        data = json.loads(response)
    except Exception:
        data = {
            "schema_type": "Star Schema",
            "model_definition_json": {"fact": "fact_table", "dimensions": ["dim_table"]},
            "mermaid_code": response,
            "explanation": "Dimensional schema model created.",
            "optimization_notes": "None",
            "business_logic": "Standard warehousing schema.",
            "expected_output": "Mermaid ER relational representation."
        }
        
    return {
        **state,
        "current_agent": "Data Modeling Agent",
        "generated_output": {
            "schema_type": data.get("schema_type"),
            "model_definition_json": data.get("model_definition_json"),
            "mermaid_code": data.get("mermaid_code")
        },
        "explanation": {
            "why": data.get("explanation"),
            "optimization": data.get("optimization_notes"),
            "business_logic": data.get("business_logic"),
            "expected_output": data.get("expected_output")
        }
    }
