import { useState } from "react";
import { ask } from "./api.js";
import Chart from "./Chart.jsx";
import ResultTable from "./ResultTable.jsx";

const EXAMPLES = [
  "Revenue by product category",
  "Top 5 customers by number of orders",
  "Monthly revenue for 2025",
  "Which country has the most customers?",
];

function Answer({ a }) {
  return (
    <section className="card">
      <h3>{a.question}</h3>

      <details open>
        <summary>Generated SQL{a.attempts > 1 && ` (fixed itself after ${a.attempts - 1} retr${a.attempts === 2 ? "y" : "ies"})`}</summary>
        <pre>{a.sql}</pre>
      </details>

      {a.history.filter((h) => h.error).length > 0 && (
        <details>
          <summary>Failed attempts</summary>
          {a.history.filter((h) => h.error).map((h, i) => (
            <div key={i} className="attempt">
              <pre>{h.sql}</pre>
              <p className="error">{h.error}</p>
            </div>
          ))}
        </details>
      )}

      {a.error ? (
        <p className={a.blocked ? "blocked" : "error"}>{a.error}</p>
      ) : (
        <>
          <Chart chart={a.chart} />
          <ResultTable columns={a.columns} rows={a.rows} truncated={a.truncated} />
        </>
      )}
    </section>
  );
}

export default function App() {
  const [question, setQuestion] = useState("");
  const [answers, setAnswers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [failure, setFailure] = useState("");

  async function submit(q) {
    q = (q ?? question).trim();
    if (q.length < 3 || loading) return;
    setLoading(true);
    setFailure("");
    try {
      const a = await ask(q);
      setAnswers((prev) => [a, ...prev]);
      setQuestion("");
    } catch (e) {
      setFailure(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main>
      <h1>Ask your data</h1>
      <p className="muted">Plain-English questions in, SQL + results + chart out. Read-only.</p>

      <form onSubmit={(e) => { e.preventDefault(); submit(); }}>
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="e.g. What is the revenue by product category?"
          maxLength={500}
        />
        <button disabled={loading}>{loading ? "Thinking…" : "Ask"}</button>
      </form>

      <div className="examples">
        {EXAMPLES.map((ex) => (
          <button key={ex} type="button" className="chip" onClick={() => submit(ex)}>{ex}</button>
        ))}
      </div>

      {failure && <p className="error">{failure}</p>}
      {answers.map((a, i) => <Answer key={answers.length - i} a={a} />)}
    </main>
  );
}
