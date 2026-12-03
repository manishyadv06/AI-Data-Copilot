import json
from backend.agents.state import AgentState
from backend.services.llm_service import llm_service

async def quality_agent_node(state: AgentState) -> AgentState:
    prompt = state.get("input_prompt", "")
    file_meta = state.get("file_metadata")
    
    context = ""
    if file_meta:
        context = f"Uploaded file context: filename={file_meta.get('filename')}, columns={file_meta.get('columns')}\n"
        
    full_prompt = f"{context}Generate data quality validation rules and violations report template. Request: {prompt}. Return output as JSON with fields: rules_json, violations_json, explanation, optimization_notes, business_logic, expected_output."
    
    response = await llm_service.generate(
        prompt=full_prompt,
        system_prompt="You are a Data Quality Agent. Detect anomalies and enforce schemas. Return ONLY JSON."
    )
    
    try:
        data = json.loads(response)
    except Exception:
        data = {
            "rules_json": {"checks": [{"column": "id", "assertion": "not_null"}]},
            "violations_json": {"violations": []},
            "explanation": "Data quality test rules established.",
            "optimization_notes": "None",
            "business_logic": "Basic data quality validation.",
            "expected_output": "Validation assertions and reports."
        }
        
    return {
        **state,
        "current_agent": "Data Quality Agent",
        "generated_output": {
            "rules_json": data.get("rules_json"),
            "violations_json": data.get("violations_json")
        },
        "explanation": {
            "why": data.get("explanation"),
            "optimization": data.get("optimization_notes"),
            "business_logic": data.get("business_logic"),
            "expected_output": data.get("expected_output")
        }
    }
