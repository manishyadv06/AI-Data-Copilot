from langgraph.graph import StateGraph, END
from backend.agents.state import AgentState
from backend.agents.sql_agent import sql_agent_node
from backend.agents.etl_agent import etl_agent_node
from backend.agents.modeling_agent import modeling_agent_node
from backend.agents.quality_agent import quality_agent_node
from backend.agents.profiling_agent import profiling_agent_node
from backend.agents.dbt_agent import dbt_agent_node
from backend.agents.metadata_agent import metadata_agent_node

import logging

logger = logging.getLogger("backend.agents.supervisor")

def route_agent(state: AgentState) -> str:
    """
    Looks at state['next_agent'] or keywords in prompt to route to the correct agent node.
    """
    next_agent = state.get("next_agent")
    if next_agent:
        agent_clean = next_agent.lower().strip()
        if "sql" in agent_clean:
            return "sql_agent"
        elif "etl" in agent_clean or "dag" in agent_clean or "pipeline" in agent_clean:
            return "etl_agent"
        elif "modeling" in agent_clean or "schema" in agent_clean or "model" in agent_clean:
            return "modeling_agent"
        elif "quality" in agent_clean:
            return "quality_agent"
        elif "profiling" in agent_clean or "profile" in agent_clean:
            return "profiling_agent"
        elif "dbt" in agent_clean:
            return "dbt_agent"
        elif "metadata" in agent_clean or "catalog" in agent_clean or "lineage" in agent_clean:
            return "metadata_agent"
            
    # Keywords-based fallback routing
    prompt = state.get("input_prompt", "").lower()
    if "sql" in prompt or "select" in prompt:
        return "sql_agent"
    elif "etl" in prompt or "airflow" in prompt or "dag" in prompt or "pipeline" in prompt:
        return "etl_agent"
    elif "star schema" in prompt or "snowflake" in prompt or "dimension" in prompt:
        return "modeling_agent"
    elif "quality" in prompt or "validation" in prompt or "assertion" in prompt:
        return "quality_agent"
    elif "profile" in prompt or "statistics" in prompt or "null" in prompt or "cardinality" in prompt:
        return "profiling_agent"
    elif "dbt" in prompt:
        return "dbt_agent"
    elif "metadata" in prompt or "catalog" in prompt or "lineage" in prompt or "governance" in prompt:
        return "metadata_agent"
        
    # Default fallback
    return "sql_agent"

# Initialize StateGraph
builder = StateGraph(AgentState)

# Add all nodes
builder.add_node("sql_agent", sql_agent_node)
builder.add_node("etl_agent", etl_agent_node)
builder.add_node("modeling_agent", modeling_agent_node)
builder.add_node("quality_agent", quality_agent_node)
builder.add_node("profiling_agent", profiling_agent_node)
builder.add_node("dbt_agent", dbt_agent_node)
builder.add_node("metadata_agent", metadata_agent_node)

# Set conditional entrypoint based on route_agent function
builder.set_conditional_entry_point(
    route_agent,
    {
        "sql_agent": "sql_agent",
        "etl_agent": "etl_agent",
        "modeling_agent": "modeling_agent",
        "quality_agent": "quality_agent",
        "profiling_agent": "profiling_agent",
        "dbt_agent": "dbt_agent",
        "metadata_agent": "metadata_agent"
    }
)

# Connect each agent node directly to END to complete the single-hop execution for Phase 1
builder.add_edge("sql_agent", END)
builder.add_edge("etl_agent", END)
builder.add_edge("modeling_agent", END)
builder.add_edge("quality_agent", END)
builder.add_edge("profiling_agent", END)
builder.add_edge("dbt_agent", END)
builder.add_edge("metadata_agent", END)

# Compile graph
workflow = builder.compile()
logger.info("LangGraph Agent framework initialized successfully.")
