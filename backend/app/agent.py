"""LangGraph agent: generate SQL -> validate -> execute -> (on error) rewrite & retry."""
import re
from typing import Callable, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

from .charts import suggest_chart
from .config import settings
from .db import SQLGLOT_DIALECT, QueryResult, QueryTimeout, engine, run_query
from .guardrails import UnsafeQueryError, validate_select
from .schema import describe_schema

# llm: list of messages in, plain text out. Keeps the graph easy to test.
LLM = Callable[[list], str]

SYSTEM_PROMPT = """You are a careful data analyst who writes {dialect} SQL.

Database schema:
{schema}

Rules:
- Reply with ONE read-only SELECT statement and nothing else. No explanation.
- Only use tables and columns that exist in the schema above.
- Never modify data or schema. If the user asks for that, reply with exactly: CANNOT_ANSWER
- Prefer explicit JOINs, and alias aggregate columns with readable names.
- Revenue means SUM(order_items.quantity * order_items.unit_price) over orders whose status is not 'cancelled' or 'refunded', unless the user says otherwise.
- If the question can't be answered from this schema, reply with exactly: CANNOT_ANSWER"""

FIX_PROMPT = """That query failed.

Query:
{sql}

Error:
{error}

Write a corrected version. Reply with ONE SELECT statement only."""


class AgentState(TypedDict, total=False):
    question: str
    schema: str
    sql: str
    error: str | None
    blocked: bool
    attempts: int
    result: QueryResult | None
    chart: dict | None
    history: list[dict]  # every sql attempt + what went wrong


def extract_sql(text: str) -> str:
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, re.S | re.I)
    return (m.group(1) if m else text).strip()


def default_llm() -> LLM:
    from langchain_anthropic import ChatAnthropic

    model = ChatAnthropic(model=settings.model_name, api_key=settings.anthropic_api_key,
                          temperature=0, max_tokens=1024)

    def call(messages: list) -> str:
        content = model.invoke(messages).content
        if isinstance(content, list):
            content = "".join(b.get("text", "") for b in content if isinstance(b, dict))
        return content

    return call


def build_agent(llm: LLM | None = None, eng=None, schema_text: str | None = None):
    llm = llm or default_llm()
    schema_cache = {"text": schema_text}

    def get_schema(state: AgentState) -> AgentState:
        if schema_cache["text"] is None:
            schema_cache["text"] = describe_schema(eng or engine)
        return {"schema": schema_cache["text"], "attempts": 0, "history": []}

    def generate(state: AgentState) -> AgentState:
        messages = [
            SystemMessage(SYSTEM_PROMPT.format(dialect=SQLGLOT_DIALECT, schema=state["schema"])),
            HumanMessage(state["question"]),
        ]
        sql = extract_sql(llm(messages))
        return {"sql": sql}

    def execute(state: AgentState) -> AgentState:
        sql = state["sql"]
        attempts = state.get("attempts", 0) + 1
        history = list(state.get("history", []))

        if sql.strip().upper().startswith("CANNOT_ANSWER"):
            history.append({"sql": sql, "error": "Model said it can't answer this."})
            return {"error": "I can't answer that from this database.", "blocked": True,
                    "attempts": attempts, "history": history}
        try:
            safe_sql = validate_select(sql, SQLGLOT_DIALECT, settings.max_rows)
            result = run_query(safe_sql, eng)
        except UnsafeQueryError as e:
            history.append({"sql": sql, "error": str(e)})
            # no point retrying, the model was asked to do something it shouldn't
            return {"error": f"Blocked by guardrails: {e}", "blocked": True,
                    "attempts": attempts, "history": history}
        except QueryTimeout as e:
            history.append({"sql": sql, "error": str(e)})
            return {"error": str(e), "attempts": attempts, "history": history}
        except Exception as e:
            msg = str(getattr(e, "orig", e))
            history.append({"sql": sql, "error": msg})
            return {"error": msg, "attempts": attempts, "history": history}

        history.append({"sql": safe_sql, "error": None})
        return {"sql": safe_sql, "result": result, "error": None, "attempts": attempts,
                "history": history}

    def fix(state: AgentState) -> AgentState:
        messages = [
            SystemMessage(SYSTEM_PROMPT.format(dialect=SQLGLOT_DIALECT, schema=state["schema"])),
            HumanMessage(state["question"]),
            HumanMessage(FIX_PROMPT.format(sql=state["sql"], error=state["error"])),
        ]
        return {"sql": extract_sql(llm(messages))}

    def finalize(state: AgentState) -> AgentState:
        return {"chart": suggest_chart(state["result"])}

    def route(state: AgentState) -> str:
        if not state.get("error"):
            return "finalize"
        if state.get("blocked") or state["attempts"] > settings.max_retries:
            return "end"
        return "fix"

    g = StateGraph(AgentState)
    g.add_node("get_schema", get_schema)
    g.add_node("generate", generate)
    g.add_node("execute", execute)
    g.add_node("fix", fix)
    g.add_node("finalize", finalize)
    g.add_edge(START, "get_schema")
    g.add_edge("get_schema", "generate")
    g.add_edge("generate", "execute")
    g.add_conditional_edges("execute", route, {"finalize": "finalize", "fix": "fix", "end": END})
    g.add_edge("fix", "execute")
    g.add_edge("finalize", END)
    return g.compile()
