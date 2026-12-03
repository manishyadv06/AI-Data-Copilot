<div align="center">

![DataForge AI Banner](assets/hero-banner.png)

# DataForge AI

**AI-Powered Data Engineering Copilot**

[![CI](https://github.com/HexCrystal69/AI_Data_Engineer_Copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/HexCrystal69/AI_Data_Engineer_Copilot/actions)
[![Python](https://img.shields.io/badge/Python-3.10-blue?logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green?logo=fastapi)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-orange)](https://github.com/langchain-ai/langgraph)
[![Docker](https://img.shields.io/badge/Docker-Compose-blue?logo=docker)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

</div>

---

## Overview

**DataForge AI** is an enterprise-grade, AI-powered data engineering assistant that uses a **LangGraph multi-agent architecture** to automate the most time-consuming tasks in the modern data stack.

Upload a dataset, describe what you need, and DataForge AI routes your request to the right specialized AI agent — generating production-ready SQL queries, Airflow ETL DAGs, dbt transformation models, data quality assertions, schema diagrams, metadata catalogs, and documentation — all in seconds.

---

## Why DataForge AI?

| Traditional Workflow | With DataForge AI |
|---|---|
| Write SQL manually, debug for hours | Generate optimized SQL with business logic explanation in seconds |
| Build Airflow DAGs from scratch | Describe your pipeline, receive complete Python DAG code |
| Design schemas in external tools | Generate star/snowflake ER diagrams from a text prompt |
| Write dbt models manually | Auto-generate staging models, tests, and docs YAML |
| Run custom profiling scripts | Upload CSV/Excel/Parquet and get instant column-level statistics |
| Document pipelines manually | Generate business, technical, and data dictionary docs on demand |

---

## Key Features

- 🔮 **AI SQL Generator** — Write, optimize, and explain SQL queries with business context
- 🔄 **ETL DAG Builder** — Generate Airflow DAGs for data ingestion pipelines
- 🏛️ **Data Modeling** — Design star/snowflake schemas and render ER diagrams with Mermaid.js
- 🧪 **dbt Architect** — Create staging models, source YAML, test configs, and doc blocks
- ✅ **Data Quality Assertions** — Define rules, detect violations, and surface constraint failures
- 📊 **Exploratory Data Profiler** — Upload CSV, Excel, or Parquet to profile nulls, cardinality, outliers, distributions
- 🗂️ **Metadata Catalog & Lineage** — Auto-generate data dictionaries and lineage graphs
- 📄 **Documentation Generator** — Technical and business documentation from agent run outputs
- 💬 **Explanation Mode** — Every generated artifact includes reasoning, optimization notes, and expected output

---

## Enterprise Features

- **LangGraph Multi-Agent Orchestration** — Stateful agent routing with conditional entry points
- **PostgreSQL Persistence** — All agent runs, outputs, and user data persisted to relational DB
- **Redis Session Caching** — Chat sessions cached with TTL for sub-millisecond retrieval
- **Apache Airflow Integration** — DAGs are deployable directly from the generated pipeline code
- **Prometheus + Grafana Monitoring** — Full observability stack with pre-configured dashboards
- **Structured Logging** — Timestamped JSON-compatible logs across all services

---

## Security Features

- **JWT Authentication** — Stateless token-based auth with 24-hour expiry
- **RBAC (Role-Based Access Control)** — Admin and user roles with enforced endpoint guards
- **Password Strength Validation** — Min 8 chars, uppercase, lowercase, digit requirements
- **bcrypt Password Hashing** — Passwords never stored in plaintext
- **First-User Auto-Promotion** — First registered user automatically becomes admin
- **50MB Upload Guard** — Server-side file size enforcement
- **Environment Secret Isolation** — No secrets hardcoded; all loaded from environment

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        DataForge AI System                          │
│                                                                     │
│   Browser / API Client                                              │
│        │                                                            │
│        ▼                                                            │
│   ┌─────────┐     ┌───────────┐     ┌────────────────────────────┐ │
│   │ FastAPI │────▶│ JWT Auth  │────▶│     LangGraph Supervisor   │ │
│   │ Backend │     │ + RBAC    │     │                            │ │
│   └────┬────┘     └───────────┘     │  ┌──────┐  ┌─────────┐   │ │
│        │                            │  │ SQL  │  │   ETL   │   │ │
│        │ ┌──────────────────────┐   │  │Agent │  │  Agent  │   │ │
│        ├─│ Prometheus Metrics   │   │  └──────┘  └─────────┘   │ │
│        │ └──────────────────────┘   │  ┌──────────┐ ┌───────┐  │ │
│        │                            │  │ Modeling │ │  dbt  │  │ │
│        ▼                            │  │  Agent   │ │ Agent │  │ │
│   ┌─────────┐   ┌─────────────┐     │  └──────────┘ └───────┘  │ │
│   │Postgres │   │   Redis     │     │  ┌──────────┐ ┌────────┐ │ │
│   │   DB    │   │   Cache     │     │  │ Profiling│ │Quality │ │ │
│   └─────────┘   └─────────────┘     │  │  Agent   │ │ Agent  │ │ │
│                                     │  └──────────┘ └────────┘ │ │
│   ┌─────────┐   ┌─────────────┐     │  ┌──────────────────────┐│ │
│   │ Airflow │   │    Groq     │◀────│  │   Metadata Agent     ││ │
│   │  DAGs   │   │ (GPT-OSS)   │     │  └──────────────────────┘│ │
│   └─────────┘   └─────────────┘     └────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Agent Workflow Diagram

```
User Request
     │
     ▼
┌──────────────┐
│  Supervisor  │  ← Reads next_agent hint or keyword-routes prompt
│  (Router)    │
└──────┬───────┘
       │
  ┌────┴────────────────────────────────────────┐
  │                                             │
  ▼        ▼        ▼        ▼        ▼        ▼        ▼
SQL     ETL    Modeling  Quality  Profiling  dbt    Metadata
Agent  Agent   Agent     Agent    Agent     Agent    Agent
  │        │        │         │        │       │        │
  └────────┴────────┴─────────┴────────┴───────┴────────┘
                              │
                              ▼
                    Structured JSON Output
                              │
                    ┌─────────┴──────────┐
                    │  Persist to DB     │
                    │  Cache in Redis    │
                    │  Return to Client  │
                    └────────────────────┘
```

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Web Framework** | FastAPI 0.111 | REST API, async routing |
| **AI Orchestration** | LangGraph 0.0.65 | Multi-agent state machine |
| **LLM** | Groq API (OpenAI GPT-OSS) | OpenAI-compatible inference for open-weight models |
| **Database** | PostgreSQL 16 | Persistent data storage |
| **Caching** | Redis 7 | Session state and caching |
| **Orchestration** | Apache Airflow 2.7 | DAG scheduling and execution |
| **Monitoring** | Prometheus + Grafana | Metrics collection and dashboards |
| **Authentication** | JWT + bcrypt | Secure token auth |
| **Data Processing** | Pandas, PyArrow, openpyxl | File parsing and profiling |
| **Frontend** | HTML5, CSS3, Vanilla JS | Single-page application |
| **Containerization** | Docker Compose | Local and cloud deployment |
| **CI/CD** | GitHub Actions | Lint, test, build, security scan |

---

## Installation

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- [Groq API key](https://console.groq.com/keys) for GPT-OSS model inference
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/HexCrystal69/AI_Data_Engineer_Copilot.git
cd AI_Data_Engineer_Copilot
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and set your values:

```env
POSTGRES_PASSWORD=your_strong_password
JWT_SECRET_KEY=your_generated_secret   # python -c "import secrets; print(secrets.token_hex(32))"
GRAFANA_ADMIN_PASSWORD=your_grafana_password
```

### 3. Configure Groq Model (Optional — fallback mode available without it)

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

---

## Docker Setup

### Start All Services

```bash
docker compose up --build
```

This launches:

| Service | URL | Credentials |
|---|---|---|
| **DataForge AI App** | http://localhost:8000 | Register via UI |
| **API Docs (Swagger)** | http://localhost:8000/docs | — |
| **Apache Airflow** | http://localhost:8080 | admin / (set in .env) |
| **Prometheus** | http://localhost:9090 | — |
| **Grafana** | http://localhost:3000 | admin / (set in .env) |

### Health Check

```bash
curl http://localhost:8000/api/health
```

Expected response:
```json
{
  "status": "healthy",
  "services": {
    "database": "connected",
    "redis": "connected",
    "groq": "connected"
  }
}
```

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `POSTGRES_PASSWORD` | ✅ | PostgreSQL password |
| `JWT_SECRET_KEY` | ✅ | JWT signing secret (generate with `secrets.token_hex(32)`) |
| `GROQ_API_KEY` | — | Groq API key for hosted GPT-OSS inference |
| `GROQ_BASE_URL` | — | OpenAI-compatible Groq endpoint (default: `https://api.groq.com/openai/v1`) |
| `GROQ_MODEL` | — | Model name (default: `openai/gpt-oss-120b`) |
| `REDIS_URL` | — | Redis connection string |
| `ENVIRONMENT` | — | `development` or `production` |
| `GRAFANA_ADMIN_PASSWORD` | — | Grafana admin password |

See [`.env.example`](.env.example) for the full list.

---

## API Documentation

Interactive API docs are available at `http://localhost:8000/docs` when running.

### Authentication

```bash
# Register
POST /api/auth/register
{"username": "alice", "email": "alice@example.com", "password": "Password123"}

# Login
POST /api/auth/login
form: username=alice&password=Password123
→ Returns JWT access token

# Get Profile
GET /api/auth/me
Headers: Authorization: Bearer <token>
```

### Core Endpoints

```bash
# Upload a dataset
POST /api/upload
file: <CSV, Excel, or Parquet>

# Chat with any agent
POST /api/chat
data: {message, agent_type, file_id?, session_id?}

# Specialized agent endpoints
POST /api/sql/generate          # SQL Agent
POST /api/etl/generate          # ETL/Airflow Agent
POST /api/model/generate        # Data Modeling Agent
POST /api/quality/check         # Data Quality Agent
POST /api/profile/file          # Data Profiling Agent
POST /api/dbt/generate          # dbt Agent
POST /api/metadata/generate     # Metadata Catalog Agent
POST /api/docs/generate         # Documentation Generator

# History
GET  /api/history               # User's run history (Admin sees all)

# System
GET  /api/health                # Health check
GET  /api/version               # App version
GET  /metrics                   # Prometheus metrics endpoint
```

### Admin Endpoints

```bash
# List all users (Admin only)
GET /api/auth/admin/users
Headers: Authorization: Bearer <admin_token>
```

---

## Authentication & RBAC

- **First registered user** automatically becomes `admin`
- **Subsequent users** are assigned `user` role
- **Admin** can view all `/history` records and access `/api/auth/admin/users`
- **User** can only view their own history; receives `403` on admin endpoints
- Passwords are validated for strength and stored as `bcrypt` hashes

---

## Monitoring

### Prometheus Metrics

Access raw metrics at `http://localhost:8000/metrics`

| Metric | Type | Description |
|---|---|---|
| `dataforge_requests_total` | Counter | Total HTTP requests by method/endpoint/status |
| `dataforge_request_latency_seconds` | Histogram | Request latency by endpoint |
| `dataforge_agent_execution_seconds` | Histogram | Agent execution time by agent type |
| `dataforge_agent_runs_total` | Counter | Total agent invocations by type |
| `dataforge_llm_response_seconds` | Histogram | LLM provider response time |
| `dataforge_llm_fallbacks_total` | Counter | Number of LLM fallback triggers |
| `dataforge_active_users` | Gauge | Current active user count |
| `dataforge_db_query_seconds` | Histogram | Database query latency |

### Grafana Dashboard

Open `http://localhost:3000`, login with admin credentials, and the DataForge AI dashboard is pre-provisioned.

---

## CI/CD

GitHub Actions runs on every push and pull request to `main`:

| Job | Description |
|---|---|
| **Lint** | Ruff static analysis |
| **Test** | Pytest suite (47 tests) |
| **Docker Build** | Validates container image builds |
| **Security Scan** | Bandit security analysis on backend/ |

---

## Deployment

### Railway (Recommended)

1. Fork this repository
2. Create a new Railway project and link the repo
3. Add managed **PostgreSQL** and **Redis** plugins
4. Set environment variables: `POSTGRES_PASSWORD`, `JWT_SECRET_KEY`, `REDIS_URL`, `DATABASE_URL`
5. Railway auto-detects `railway.toml` and deploys

### Render / Fly.io

Use `Procfile`:
```
web: uvicorn backend.main:app --host 0.0.0.0 --port $PORT --workers 2
```

### AWS EC2 / Azure VM

```bash
git clone https://github.com/HexCrystal69/AI_Data_Engineer_Copilot.git
cd AI_Data_Engineer_Copilot
cp .env.example .env && vim .env   # Set secrets
docker compose up -d
```

---

## Testing

```bash
# Install test dependencies
pip install pytest==8.2.2 pytest-asyncio==0.23.7 httpx==0.27.0

# Run full test suite
pytest tests/ -v
```

**Test Coverage (47 tests):**

| Category | Tests |
|---|---|
| Redis Service | 5 |
| Database Models | 11 |
| LangGraph Agents | 7 |
| API Route Endpoints | 17 |
| Docs & Export | 5 |
| Auth & RBAC Flow | 1 (comprehensive) |
| Version Endpoint | 1 |

---

## Screenshots

<table>
  <tr>
    <td><img src="assets/dashboard.png" alt="Dashboard" width="400"/><br/><em>Main Dashboard</em></td>
    <td><img src="assets/login-screen.png" alt="Login Screen" width="400"/><br/><em>JWT Authentication</em></td>
  </tr>
  <tr>
    <td><img src="assets/sql-generator.png" alt="SQL Generator" width="400"/><br/><em>AI SQL Generator</em></td>
    <td><img src="assets/profiler.png" alt="Data Profiler" width="400"/><br/><em>Exploratory Data Profiler</em></td>
  </tr>
  <tr>
    <td><img src="assets/er-diagram.png" alt="ER Diagram" width="400"/><br/><em>Data Modeling & ER Diagrams</em></td>
    <td><em>Grafana Dashboard — run locally to see live metrics</em></td>
  </tr>
</table>

---

## Project Structure

```
AI_Data_Engineer_Copilot/
├── .github/
│   └── workflows/
│       └── ci.yml              # Lint, Test, Docker Build, Security Scan
├── backend/
│   ├── agents/
│   │   ├── supervisor.py       # LangGraph state machine and routing
│   │   ├── sql_agent.py        # SQL query generation agent
│   │   ├── etl_agent.py        # Airflow DAG generation agent
│   │   ├── modeling_agent.py   # Data modeling / ER diagram agent
│   │   ├── quality_agent.py    # Data quality assertion agent
│   │   ├── profiling_agent.py  # Dataset profiling agent
│   │   ├── dbt_agent.py        # dbt model generation agent
│   │   ├── metadata_agent.py   # Metadata catalog and lineage agent
│   │   └── state.py            # AgentState TypedDict
│   ├── database/
│   │   ├── connection.py       # SQLAlchemy engine and session
│   │   ├── models.py           # All ORM models
│   │   └── migrations.py       # Idempotent ALTER TABLE migrations
│   ├── middleware/
│   │   └── metrics_middleware.py  # Prometheus HTTP metrics
│   ├── routes/
│   │   ├── api.py              # Core API endpoints
│   │   └── auth.py             # Auth endpoints (register, login, RBAC)
│   ├── services/
│   │   ├── auth_service.py     # JWT, bcrypt, RBAC dependencies
│   │   ├── llm_service.py      # Groq OpenAI-compatible client with fallback
│   │   ├── metrics.py          # Prometheus metric definitions
│   │   └── redis_service.py    # Redis cache client
│   ├── config.py               # Environment settings loader
│   ├── logging_config.py       # Structured logging setup
│   ├── main.py                 # FastAPI application entry point
│   └── version.py              # App version constants
├── frontend/
│   ├── index.html              # Single-page app shell
│   ├── app.js                  # Frontend logic
│   └── style.css               # Styles
├── monitoring/
│   ├── prometheus.yml          # Prometheus scrape config
│   └── grafana/
│       └── provisioning/       # Grafana auto-provisioned dashboards
├── dags/                       # Airflow DAG definitions
├── docs/
│   ├── architecture.md         # System architecture reference
│   └── setup_instructions.md  # Detailed local setup guide
├── scripts/
│   ├── startup.bat             # Windows local startup script
│   └── validate_deps.py        # Dependency validation utility
├── tests/
│   └── test_all.py             # Full 47-test pytest suite
├── assets/                     # Portfolio screenshots
├── .env.example                # Environment variable template
├── .gitignore
├── docker-compose.yml          # Full stack orchestration
├── Dockerfile                  # Production container image
├── Procfile                    # Railway/Render deployment config
├── railway.toml                # Railway deployment settings
└── requirements.txt            # Runtime Python dependencies
```

---

## Future Roadmap

- [ ] Stream agent responses in real-time via SSE
- [ ] Multi-file dataset joins and relationship inference
- [ ] Export generated artifacts as downloadable files (SQL, YAML, Markdown)
- [ ] Airflow DAG auto-registration via API
- [ ] User-configurable agent prompts and system templates
- [ ] Additional model provider support beyond Groq (pluggable LLM backend)

---

## Author

**Prayas Kar**

- 🐙 GitHub: [@HexCrystal69](https://github.com/HexCrystal69)
- 💼 LinkedIn: [prayas-kar-712988232](https://linkedin.com/in/prayas-kar-712988232)

---

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

<div align="center">

**Built with FastAPI · LangGraph · PostgreSQL · Redis · Airflow · Prometheus · Docker**

*⭐ Star this repository if you find it useful!*

</div>
