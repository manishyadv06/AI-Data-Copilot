# Setup and Execution Instructions

Follow these steps to run **DataForge AI** locally within the Python 3.10 virtual environment.

## Prerequisites
- Python 3.10 installed on your system.
- Docker and Docker Compose (to run PostgreSQL, Redis, and Airflow services).

## Quick Start (Windows)
1. **Ensure Docker containers are running**:
   ```bash
   docker-compose up -d
   ```
2. **Execute the startup script**:
   Simply run the `startup.bat` file in your terminal:
   ```cmd
   startup.bat
   ```

This script will automatically:
- Validate your virtual environment dependencies using `validate_deps.py`.
- Execute the test suite containing 40+ integration tests via `pytest`.
- Start the FastAPI backend and web server.

## Manual Execution Steps
If you prefer running commands manually:

1. **Activate the virtual environment**:
   ```powershell
   .venv\Scripts\Activate.ps1
   ```
2. **Verify dependencies**:
   ```bash
   python validate_deps.py
   ```
3. **Execute testing suite**:
   ```bash
   pytest
   ```
4. **Launch backend API & Frontend web interface**:
   ```bash
   uvicorn backend.main:app --reload
   ```
   Open `http://localhost:8000` to access the dashboard.
