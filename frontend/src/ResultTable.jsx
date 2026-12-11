export default function ResultTable({ columns, rows, truncated }) {
  if (!columns.length) return null;
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>{columns.map((c) => <th key={c}>{c}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>{r.map((cell, j) => <td key={j}>{String(cell ?? "NULL")}</td>)}</tr>
          ))}
        </tbody>
      </table>
      <p className="muted">
        {rows.length} row{rows.length === 1 ? "" : "s"}
        {truncated && " (capped, there were more)"}
      </p>
    </div>
  );
}
