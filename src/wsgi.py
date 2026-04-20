"""
WSGI entry point for production deployment.

Usage:
  Linux/Docker:  gunicorn -w 2 -b 0.0.0.0:5000 wsgi:app
  Windows:       waitress-serve --host=0.0.0.0 --port=5000 wsgi:app
"""
import sys
import os

# Ensure src/ is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app  # noqa: E402

if __name__ == "__main__":
    app.run()
