"""Picks a chart type from the shape of the result. No LLM needed for this part,
it's cheaper and more predictable."""
from datetime import date, datetime
from typing import Any

from .db import QueryResult

DATE_HINTS = ("date", "month", "year", "day", "week", "time")


def _is_number(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def suggest_chart(result: QueryResult) -> dict | None:
    cols, rows = result.columns, result.rows
    if len(cols) < 2 or len(rows) < 2:
        return None

    first_row = rows[0]
    num_idx = [i for i, v in enumerate(first_row) if _is_number(v)]
    label_idx = [i for i in range(len(cols)) if i not in num_idx]
    if not num_idx or not label_idx:
        return None

    x = label_idx[0]
    x_name = cols[x]
    looks_temporal = (
        isinstance(first_row[x], (date, datetime))
        or any(h in x_name.lower() for h in DATE_HINTS)
    )

    # skip id-like numeric columns as series
    y_idx = [i for i in num_idx if not cols[i].lower().endswith("id")] or num_idx
    y_idx = y_idx[:3]

    if looks_temporal:
        kind = "line"
    elif len(y_idx) == 1 and len(rows) <= 6 and all((r[y_idx[0]] or 0) >= 0 for r in rows):
        kind = "pie"
    else:
        kind = "bar"

    return {
        "type": kind,
        "x": x_name,
        "y": [cols[i] for i in y_idx],
        "data": [
            {cols[i]: (str(r[i]) if i == x else r[i]) for i in [x, *y_idx]}
            for r in rows[:200]
        ],
    }
