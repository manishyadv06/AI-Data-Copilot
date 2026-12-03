import json
from backend.agents.state import AgentState
from backend.services.llm_service import llm_service

async def sql_agent_node(state: AgentState) -> AgentState:
    prompt = state.get("input_prompt", "")
    file_meta = state.get("file_metadata")
    
    context = ""
    if file_meta:
        context = f"Uploaded file context: filename={file_meta.get('filename')}, columns={file_meta.get('columns')}\n"
        
    full_prompt = f"{context}Generate a SQL query for the following request: {prompt}. Return output as JSON with fields: sql_query, explanation, optimization_notes, business_logic, expected_output."
    
    response = await llm_service.generate(
        prompt=full_prompt,
        system_prompt="You are a SQL Agent. Generate and optimize production-grade SQL queries. Return ONLY JSON."
    )
    
    try:
        data = json.loads(response)
    except Exception:
        data = {
            "sql_query": response,
            "explanation": "SQL query generated based on request.",
            "optimization_notes": "None",
            "business_logic": "Standard query logic.",
            "expected_output": "Aggregated records matching criteria."
        }
        
    return {
        **state,
        "current_agent": "SQL Agent",
        "generated_output": {"sql_query": data.get("sql_query")},
        "explanation": {
            "why": data.get("explanation"),
            "optimization": data.get("optimization_notes"),
            "business_logic": data.get("business_logic"),
            "expected_output": data.get("expected_output")
        }
    }
