# System Architecture - DataForge AI

DataForge AI is organized as a modular microservices platform.

```mermaid
graph TD
    User([Data Engineer]) -->|Interacts| UI[Frontend SPA]
    UI -->|API Requests| API[FastAPI Gateway]
    
    API -->|Read/Write| DB[(PostgreSQL)]
    API -->|Cache State| Cache[(Redis)]
    
    API -->|Orchestrates| Router[LangGraph Supervisor]
    
    Router --> SQLAgent[SQL Agent]
    Router --> ETLAgent[ETL Agent]
    Router --> ModelingAgent[Modeling Agent]
    Router --> QualityAgent[Quality Agent]
    Router --> ProfilingAgent[Profiling Agent]
    Router --> DBTAgent[dbt Agent]
    Router --> MetadataAgent[Metadata Agent]
    
    SQLAgent --> LLM[Groq / GPT-OSS]
    ETLAgent --> LLM
    ModelingAgent --> LLM
    QualityAgent --> LLM
    ProfilingAgent --> Pandas[Pandas Engine]
    DBTAgent --> LLM
    MetadataAgent --> LLM
    
    API -->|Deploys DAGs| Airflow[Apache Airflow Service]
```

## System Components

### 1. Frontend SPA (Single-Page App)
- Serves the dashboard console.
- Performs client-side schema rendering using **Mermaid.js** for ER Diagrams and Lineage.
- Exports generated templates dynamically as file downloads.

### 2. FastAPI Gateway
- Serves as the REST API layer.
- Handles multi-part file uploads (saves to `./uploads/` directory).
- Uses SQLAlchemy ORM to log audit trails and artifact history in PostgreSQL.

### 3. LangGraph Agent Supervisor
- Uses a `StateGraph` to routing requests dynamically.
- Inspects input prompts and routes processing tasks to the relevant specialized agent node.

### 4. Database Layer (PostgreSQL & Redis)
- **PostgreSQL**: Stores persistent data catalogs, generated models, schema descriptions, file registry, and auditing logs.
- **Redis**: Caches chat message histories and operational variables.
