from fastapi.testclient import TestClient

from app import main
from app.agent import build_agent
from app.db import make_engine


def test_ask_endpoint(tmp_path, monkeypatch):
    from scripts.seed_db import build
    path = tmp_path / "t.db"
    build(path)
    eng = make_engine(f"sqlite:///{path}")
    llm = lambda m: "SELECT category, COUNT(*) AS products FROM products GROUP BY category"
    monkeypatch.setattr(main, "get_agent", lambda: build_agent(llm, eng, schema_text="x"))

    c = TestClient(main.app)
    r = c.post("/api/ask", json={"question": "products per category"}).json()
    assert r["error"] is None
    assert r["columns"] == ["category", "products"]
    assert r["chart"]["type"] == "pie"  # 5 categories, one measure


def test_rejects_short_question():
    assert TestClient(main.app).post("/api/ask", json={"question": "a"}).status_code == 422
