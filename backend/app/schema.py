"""Turns the live db into a compact text description for the prompt. Including a
few sample values for low-cardinality text columns helps the model get
filters right (e.g. status = 'completed' not 'complete')."""
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

MAX_DISTINCT = 8


def describe_schema(engine: Engine) -> str:
    insp = inspect(engine)
    parts = []
    with engine.connect() as conn:
        for table in sorted(insp.get_table_names()):
            cols = insp.get_columns(table)
            pks = set(insp.get_pk_constraint(table).get("constrained_columns", []))
            lines = []
            for c in cols:
                desc = f"  {c['name']} {c['type']}"
                if c["name"] in pks:
                    desc += " PRIMARY KEY"
                if "CHAR" in str(c["type"]).upper() or "TEXT" in str(c["type"]).upper():
                    desc += _sample_values(conn, table, c["name"])
                lines.append(desc)
            for fk in insp.get_foreign_keys(table):
                lines.append(
                    f"  FOREIGN KEY ({', '.join(fk['constrained_columns'])}) "
                    f"REFERENCES {fk['referred_table']}({', '.join(fk['referred_columns'])})"
                )
            parts.append(f"TABLE {table} (\n" + "\n".join(lines) + "\n)")
    return "\n\n".join(parts)


def _sample_values(conn, table: str, col: str) -> str:
    q = text(f'SELECT DISTINCT "{col}" FROM "{table}" LIMIT {MAX_DISTINCT + 1}')
    vals = [r[0] for r in conn.execute(q) if r[0] is not None]
    if 0 < len(vals) <= MAX_DISTINCT:
        return "  -- values: " + ", ".join(repr(v) for v in vals)
    return ""
