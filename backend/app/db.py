"""Query execution. Connections are read-only at the driver level where we can
enforce it, and every query has a timeout and a row cap."""
import sqlite3
import time
from dataclasses import dataclass
from typing import Any

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine

from .config import settings


class QueryTimeout(Exception):
    pass


@dataclass
class QueryResult:
    columns: list[str]
    rows: list[list[Any]]
    truncated: bool = False


def make_engine(url: str | None = None) -> Engine:
    url = url or settings.database_url
    if url.startswith("sqlite"):
        path = url.replace("sqlite:///", "", 1)
        # mode=ro: the sqlite equivalent of a read-only db user
        engine = create_engine("sqlite://", creator=lambda: sqlite3.connect(
            f"file:{path}?mode=ro", uri=True, check_same_thread=False))
        return engine

    engine = create_engine(url, pool_pre_ping=True)

    @event.listens_for(engine, "connect")
    def _readonly(dbapi_con, _):  # postgres: belt and braces on top of the role
        cur = dbapi_con.cursor()
        cur.execute(f"SET statement_timeout = {settings.query_timeout_seconds * 1000}")
        cur.execute("SET default_transaction_read_only = on")
        cur.close()
        dbapi_con.commit()

    return engine


engine = make_engine()
dialect = engine.dialect.name  # "sqlite" / "postgresql"
SQLGLOT_DIALECT = {"postgresql": "postgres"}.get(dialect, dialect)


def run_query(sql: str, eng: Engine | None = None, max_rows: int | None = None,
              timeout: int | None = None) -> QueryResult:
    eng = eng or engine
    max_rows = max_rows or settings.max_rows
    timeout = timeout or settings.query_timeout_seconds

    with eng.connect() as conn:
        raw = conn.connection.driver_connection
        if eng.dialect.name == "sqlite":
            deadline = time.monotonic() + timeout
            # called every N vm instructions, returning non-zero aborts the query
            raw.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 10000)
        try:
            result = conn.execute(text(sql))
            fetched = result.fetchmany(max_rows + 1)
            columns = list(result.keys())
        except Exception as e:
            if "interrupted" in str(e).lower() or "statement timeout" in str(e).lower():
                raise QueryTimeout(f"Query took longer than {timeout}s.") from e
            raise
        finally:
            if eng.dialect.name == "sqlite":
                raw.set_progress_handler(None, 0)

    truncated = len(fetched) > max_rows
    rows = [list(r) for r in fetched[:max_rows]]
    return QueryResult(columns=columns, rows=rows, truncated=truncated)
