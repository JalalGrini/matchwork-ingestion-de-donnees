"""
Application Configuration
Reads from environment variables with sensible defaults matching the existing DW setup.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# --- DATABASE (same credentials as gold_layer.py) ---
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "job_intelligent_dw")
DB_USER = os.environ.get("DB_USER", "airflow")
DB_PASS = os.environ.get("DB_PASS", "airflow")

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# --- JWT AUTHENTICATION ---
SECRET_KEY = os.environ.get("SECRET_KEY", "matchwork-jwt-secret-key-change-in-production-2026")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("TOKEN_EXPIRE_MINUTES", "1440"))  # 24 hours

# --- APP SETTINGS ---
APP_TITLE = "MatchWork"
APP_VERSION = "1.0.0"
CORS_ORIGINS = ["*"]  # Restrict in production
