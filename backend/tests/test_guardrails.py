import pytest

from app.guardrails import UnsafeQueryError, validate_select


@pytest.mark.parametrize("sql", [
    "SELECT * FROM customers",
    "select country, count(*) from customers group by 1",
    "WITH t AS (SELECT * FROM orders) SELECT count(*) FROM t",
    "SELECT 1 UNION SELECT 2",
    "SELECT * FROM customers;",
])
def test_allows_selects(sql):
    assert validate_select(sql).upper().startswith(("SELECT", "WITH", "("))


@pytest.mark.parametrize("sql", [
    "DROP TABLE customers",
    "DELETE FROM orders",
    "UPDATE orders SET status='x'",
    "INSERT INTO customers VALUES (1)",
    "SELECT 1; DROP TABLE customers",
    "ALTER TABLE customers ADD COLUMN x INT",
    "PRAGMA table_info(customers)",
    "CREATE TABLE t AS SELECT * FROM customers",
    "SELECT * INTO backup FROM customers",
    "WITH d AS (DELETE FROM orders RETURNING *) SELECT * FROM d",
    "SELECT pg_sleep(100)",
    "",
    "   ;  ",
])
def test_blocks_unsafe(sql):
    with pytest.raises(UnsafeQueryError):
        validate_select(sql, dialect="postgres")


def test_adds_limit():
    assert "LIMIT 500" in validate_select("SELECT * FROM orders")


def test_caps_large_limit():
    assert "LIMIT 500" in validate_select("SELECT * FROM orders LIMIT 100000")


def test_keeps_small_limit():
    assert "LIMIT 5" in validate_select("SELECT * FROM orders LIMIT 5")
