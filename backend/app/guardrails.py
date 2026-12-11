"""SQL validation. The LLM output is untrusted, so we parse it and only let a
single plain SELECT through. The DB user is read-only too, this is the second layer."""
import sqlglot
from sqlglot import exp


class UnsafeQueryError(ValueError):
    pass


# anything that can write, change schema, or reach outside the db
FORBIDDEN_NODES = (
    exp.Insert, exp.Update, exp.Delete, exp.Merge, exp.Create, exp.Drop,
    exp.Alter, exp.Command, exp.TruncateTable, exp.Grant, exp.Set,
    exp.Transaction, exp.Commit, exp.Rollback, exp.Copy, exp.Into,
)
FORBIDDEN_FUNCTIONS = {
    "pg_sleep", "pg_read_file", "pg_ls_dir", "lo_import", "lo_export",
    "load_extension", "readfile", "writefile", "dblink", "sleep",
}


def validate_select(sql: str, dialect: str = "sqlite", max_rows: int = 500) -> str:
    """Returns the cleaned query with a LIMIT enforced, or raises UnsafeQueryError."""
    sql = (sql or "").strip().rstrip(";").strip()
    if not sql:
        raise UnsafeQueryError("Empty query.")

    try:
        statements = sqlglot.parse(sql, read=dialect)
    except sqlglot.errors.ParseError as e:
        raise UnsafeQueryError(f"Could not parse SQL: {e}") from e

    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        raise UnsafeQueryError("Only a single statement is allowed.")
    tree = statements[0]

    if not isinstance(tree, (exp.Select, exp.Union, exp.Subquery)):
        raise UnsafeQueryError(f"Only SELECT queries are allowed (got {type(tree).__name__}).")

    for node in tree.walk():
        if isinstance(node, FORBIDDEN_NODES):
            raise UnsafeQueryError(f"Forbidden operation: {type(node).__name__}.")
        if isinstance(node, (exp.Func, exp.Anonymous)):
            name = (node.name or node.sql_name() or "").lower()
            if name in FORBIDDEN_FUNCTIONS:
                raise UnsafeQueryError(f"Forbidden function: {name}.")

    return _enforce_limit(tree, dialect, max_rows)


def _enforce_limit(tree: exp.Expression, dialect: str, max_rows: int) -> str:
    limit = tree.args.get("limit")
    if limit is not None:
        try:
            current = int(limit.expression.name)
        except (ValueError, AttributeError):
            current = None
        if current is not None and current <= max_rows:
            return tree.sql(dialect=dialect)
    return tree.limit(max_rows).sql(dialect=dialect)
