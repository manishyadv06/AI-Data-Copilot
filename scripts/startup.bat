@echo off
echo ==========================================
echo Starting DataForge AI Setup & Validation
echo ==========================================

REM 2. Run Test Suite
echo Running Pytest Suite...
.venv\Scripts\pytest
if %errorlevel% neq 0 (
    echo [ERROR] Pytest execution failed! Please check logs.
    exit /b %errorlevel%
)

REM 3. Launch Application
echo [SUCCESS] Validation and test suite completed successfully.
echo Launching FastAPI Application on http://localhost:8000 ...
.venv\Scripts\uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
