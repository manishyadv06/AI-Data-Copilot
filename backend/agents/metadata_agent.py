import json
from backend.agents.state import AgentState
from backend.services.llm_service import llm_service


def _customer_column_description(column: str) -> str:
    normalized = column.lower().strip()
    descriptions = {
        "customerid": "Unique customer identifier and primary key for segmentation analysis.",
        "gender": "Customer gender category used for demographic segmentation.",
        "age": "Customer age in years, used to create lifecycle and age-band segments.",
        "annual income (k$)": "Customer annual income in thousands of dollars, used for purchasing power analysis.",
        "spending score (1-100)": "Behavioral score from 1 to 100 indicating relative customer spending engagement.",
    }
    return descriptions.get(normalized, f"Business definition for {column}.")


def _default_dictionary(file_meta):
    columns = file_meta.get("columns") if file_meta else []
    return {column: _customer_column_description(column) for column in columns} or {
        "source_file": "Uploaded source dataset used for catalog and lineage generation."
    }


def _default_lineage_json(file_meta):
    filename = file_meta.get("filename") if file_meta else "source_dataset.csv"
    return {
        "nodes": [filename, "stg_customers", "dim_customer", "mart_customer_segments"],
        "edges": [
            {"from": filename, "to": "stg_customers"},
            {"from": "stg_customers", "to": "dim_customer"},
            {"from": "dim_customer", "to": "mart_customer_segments"},
        ],
    }


def _default_lineage_mermaid(file_meta):
    filename = file_meta.get("filename") if file_meta else "source_dataset.csv"
    safe_filename = filename.replace('"', "'")
    return f'''graph TD
    raw["Raw file: {safe_filename}"] --> profile["Profile columns and data types"]
    profile --> clean["Validate CustomerID, ranges, and nulls"]
    clean --> dim["dim_customer"]
    dim --> mart["mart_customer_segments"]
    mart --> dashboard["Marketing segmentation dashboard"]'''


def _clean_mermaid_code(value, file_meta):
    if not isinstance(value, str) or not value.strip():
        return _default_lineage_mermaid(file_meta)
    code = value.strip()
    if code.startswith("```"):
        lines = code.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        code = "\n".join(lines).strip()
    return code or _default_lineage_mermaid(file_meta)

async def metadata_agent_node(state: AgentState) -> AgentState:
    prompt = state.get("input_prompt", "")
    file_meta = state.get("file_metadata")
    
    context = ""
    if file_meta:
        context = f"Uploaded file context: filename={file_meta.get('filename')}, columns={file_meta.get('columns')}\n"
        
    full_prompt = f"{context}Generate data dictionary definitions, catalog business parameters, and a Mermaid lineage diagram. Request: {prompt}. Return output as JSON with fields: dictionary_json, definitions_json, lineage_json, lineage_mermaid, explanation, optimization_notes, business_logic, expected_output."
    
    response = await llm_service.generate(
        prompt=full_prompt,
        system_prompt="You are a Metadata Agent. Design data catalogs, capture lineages, and catalog fields. Return ONLY JSON."
    )
    
    try:
        data = json.loads(response)
    except Exception:
        data = {
            "dictionary_json": {},
            "definitions_json": {},
            "lineage_json": {},
            "lineage_mermaid": "graph TD\n    source --> target",
            "explanation": "Governance metadata catalog entries generated.",
            "optimization_notes": "None",
            "business_logic": "Corporate governance specifications.",
            "expected_output": "Data catalogs and lineage flows."
        }

    dictionary_json = data.get("dictionary_json") or _default_dictionary(file_meta)
    definitions_json = data.get("definitions_json") or {
        "domain": "Customer Segmentation Analytics",
        "source_file": file_meta.get("filename") if file_meta else "source_dataset.csv",
        "grain": "One row per customer",
        "owner": "Marketing Analytics",
        "quality_expectations": "Unique CustomerID, valid demographic values, non-negative income, and spending score between 1 and 100.",
    }
    lineage_json = data.get("lineage_json") or _default_lineage_json(file_meta)
    lineage_mermaid = _clean_mermaid_code(data.get("lineage_mermaid"), file_meta)
        
    return {
        **state,
        "current_agent": "Metadata Agent",
        "generated_output": {
            "dictionary_json": dictionary_json,
            "definitions_json": definitions_json,
            "lineage_json": lineage_json,
            "lineage_mermaid": lineage_mermaid
        },
        "explanation": {
            "why": data.get("explanation"),
            "optimization": data.get("optimization_notes"),
            "business_logic": data.get("business_logic"),
            "expected_output": data.get("expected_output")
        }
    }
