from typing import TypedDict, List, Dict, Any, Optional

class AgentState(TypedDict):
    messages: List[Dict[str, Any]]
    next_agent: Optional[str]
    current_agent: Optional[str]
    input_prompt: str
    file_metadata: Optional[Dict[str, Any]]
    generated_output: Optional[Dict[str, Any]]
    explanation: Optional[Dict[str, Any]]
