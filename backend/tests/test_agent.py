import pytest

from app.agent import build_agent, extract_sql
from app.db import make_engine


@pytest.fixture(scope="module")
def eng(tmp_path_factory):
    from scripts.seed_db import build
    path = tmp_path_factory.mktemp("db") / "t.db"
    build(path)
    return make_engine(f"sqlite:///{path}")


def scripted(*replies):
    it = iter(replies)
    calls = []

    def llm(messages):
        calls.append(messages)
        return next(it)

    llm.calls = calls
    return llm


def run(llm, eng, q="test"):
    return build_agent(llm, eng, schema_text="TABLE customers (id, country)").invoke({"question": q})


def test_extract_sql_strips_fences():
    assert extract_sql("```sql\nSELECT 1\n```") == "SELECT 1"
    assert extract_sql("SELECT 2") == "SELECT 2"


def test_happy_path(eng):
    llm = scripted("SELECT country, COUNT(*) AS n FROM customers GROUP BY country")
    out = run(llm, eng)
    assert out["error"] is None and out["attempts"] == 1
    assert out["chart"]["type"] in ("bar", "pie")
    assert len(llm.calls) == 1


def test_self_corrects_bad_column(eng):
    llm = scripted(
        "SELECT nation, COUNT(*) FROM customers GROUP BY nation",
        "SELECT country, COUNT(*) AS n FROM customers GROUP BY country",
    )
    out = run(llm, eng)
    assert out["error"] is None
    assert out["attempts"] == 2
    assert out["history"][0]["error"] and "nation" in out["history"][0]["error"]
    # the second call must have seen the error text
    assert "no such column" in llm.calls[1][-1].content


def test_gives_up_after_max_retries(eng):
    llm = scripted(*["SELECT nope FROM customers"] * 10)
    out = run(llm, eng)
    assert out["error"] and out["attempts"] == 4  # first try + 3 retries


def test_destructive_query_is_blocked_without_retry(eng):
    llm = scripted("DELETE FROM customers")
    out = run(llm, eng, "delete all customers")
    assert out["blocked"] and "guardrails" in out["error"]
    assert out["attempts"] == 1 and len(llm.calls) == 1


def test_cannot_answer(eng):
    out = run(scripted("CANNOT_ANSWER"), eng, "what's the weather")
    assert out["error"] and out["blocked"]
