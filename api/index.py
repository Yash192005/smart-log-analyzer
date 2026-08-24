import sys
import os

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

# Override SQLite DB path to /tmp for Vercel Serverless environment
os.environ["DATABASE_URL"] = "sqlite:////tmp/logs.db"

from app.main import app

# Export ASGI app handler for Vercel Python Serverless Runtime
app = app
