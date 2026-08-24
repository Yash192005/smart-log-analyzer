import sys
import os

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

# Force writable /tmp SQLite path for Vercel Serverless Function execution
os.environ["DATABASE_URL"] = "sqlite:////tmp/logs.db"

from app.main import app

# Export ASGI app handler for Vercel Serverless Function runtime
app = app
