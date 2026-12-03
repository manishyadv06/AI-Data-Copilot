import sys
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("validate_deps")

REQUIRED_MODULES = [
    "fastapi",
    "uvicorn",
    "sqlalchemy",
    "psycopg2",
    "redis",
    "langgraph",
    "langchain_core",
    "pandas",
    "openpyxl",
    "pyarrow",
    "pytest",
    "httpx"
]

def validate():
    failed = False
    logger.info("Starting dependency validation check...")
    for mod in REQUIRED_MODULES:
        try:
            __import__(mod)
            logger.info(f"  [PASS] {mod} is installed and importable.")
        except ImportError as e:
            logger.error(f"  [FAIL] {mod} failed to import: {e}")
            failed = True
            
    if failed:
        logger.error("Dependency check failed! Please ensure you ran pip install inside the virtual environment (.venv).")
        sys.exit(1)
    else:
        logger.info("All dependencies validated successfully.")
        sys.exit(0)

if __name__ == "__main__":
    validate()
