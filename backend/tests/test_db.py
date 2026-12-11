import pytest
from sqlalchemy.exc import OperationalError

from app.db import QueryTimeout, make_engine, run_query


@pytest.fixture(scope="module")
def eng(tmp_path_factory):
    from scripts.seed_db import build
    path = tmp_path_factory.mktemp("db") / "t.db"
    build(path)
    return make_engine(f"sqlite:///{path}")


def test_select_works(eng):
    r = run_query("SELECT COUNT(*) AS n FROM customers", eng)
    assert r.columns == ["n"] and r.rows[0][0] == 120


def test_row_cap(eng):
    r = run_query("SELECT * FROM order_items", eng, max_rows=10)
    assert len(r.rows) == 10 and r.truncated


def test_db_is_really_read_only(eng):
    with pytest.raises(OperationalError):
        run_query("DELETE FROM customers", eng)


def test_timeout(eng):
    slow = ("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) "
            "SELECT COUNT(*) FROM c")
    with pytest.raises(QueryTimeout):
        run_query(slow, eng, timeout=1)
