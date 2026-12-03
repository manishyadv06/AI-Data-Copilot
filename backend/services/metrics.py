from prometheus_client import Counter, Histogram, Gauge

# Request metrics
REQUEST_COUNT = Counter("dataforge_requests_total", "Total HTTP requests", ["method", "endpoint", "status"])
REQUEST_LATENCY = Histogram("dataforge_request_latency_seconds", "Request latency", ["endpoint"])

# Agent metrics
AGENT_EXECUTION_TIME = Histogram("dataforge_agent_execution_seconds", "Agent execution time", ["agent_type"])
AGENT_RUNS_TOTAL = Counter("dataforge_agent_runs_total", "Total agent runs", ["agent_type"])

# LLM provider metrics
LLM_RESPONSE_TIME = Histogram("dataforge_llm_response_seconds", "LLM provider response time")
LLM_FALLBACK_COUNT = Counter("dataforge_llm_fallbacks_total", "LLM fallback triggers")

# System metrics
ACTIVE_USERS = Gauge("dataforge_active_users", "Currently active users")
DB_QUERY_TIME = Histogram("dataforge_db_query_seconds", "Database query latency", ["operation"])
