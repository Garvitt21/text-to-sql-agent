import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";

const COLORS = ["#4f7cff", "#f5a524", "#2ec4a6", "#e5484d", "#9b6bff"];

export default function Chart({ chart }) {
  if (!chart) return null;
  const { type, x, y, data } = chart;

  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height={320}>
        {type === "pie" ? (
          <PieChart>
            <Pie data={data} dataKey={y[0]} nameKey={x} outerRadius={110} label>
              {data.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
            </Pie>
            <Tooltip />
            <Legend />
          </PieChart>
        ) : type === "line" ? (
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey={x} />
            <YAxis />
            <Tooltip />
            <Legend />
            {y.map((k, i) => <Line key={k} dataKey={k} stroke={COLORS[i]} dot={false} />)}
          </LineChart>
        ) : (
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey={x} />
            <YAxis />
            <Tooltip />
            <Legend />
            {y.map((k, i) => <Bar key={k} dataKey={k} fill={COLORS[i]} />)}
          </BarChart>
        )}
      </ResponsiveContainer>
    </div>
  );
}
