import datetime as dt
import decimal
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .agent import build_agent
from .config import settings
from .db import engine
from .schema import describe_schema

app = FastAPI(title="Text-to-SQL Analytics Agent")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@lru_cache
def get_agent():
    if not settings.anthropic_api_key:
        raise HTTPException(500, "ANTHROPIC_API_KEY is not set. Copy .env.example to .env.")
    return build_agent()


def jsonable(v):
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()
    if isinstance(v, decimal.Decimal):
        return float(v)
    if isinstance(v, bytes):
        return v.hex()
    return v


@app.get("/api/health")
def health():
    return {"status": "ok", "model": settings.model_name}


@app.get("/api/schema")
def schema():
    return {"schema": describe_schema(engine)}


@app.post("/api/ask")
def ask(req: AskRequest):
    out = get_agent().invoke({"question": req.question})
    result = out.get("result")
    return {
        "question": req.question,
        "sql": out.get("sql"),
        "error": out.get("error"),
        "blocked": bool(out.get("blocked")),
        "attempts": out.get("attempts", 0),
        "history": out.get("history", []),
        "columns": result.columns if result else [],
        "rows": [[jsonable(c) for c in r] for r in result.rows] if result else [],
        "truncated": result.truncated if result else False,
        "chart": out.get("chart"),
    }
