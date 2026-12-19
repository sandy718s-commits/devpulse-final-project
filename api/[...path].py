"""Vercel catch-all Serverless Function entrypoint for /api/* routes."""

try:
    from api.index import app
except ImportError:
    from index import app
