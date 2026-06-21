import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";
import { formatPercent, formatDate } from "../lib/format";

export default function DrawdownChart({ data }) {
  const chartData = data.map((d) => ({
    date: d.date,
    Drawdown: d.drawdown * 100,
  }));

  return (
    <div className="bg-panel border border-rule p-5">
      <h3 className="font-serif text-base text-ink mb-4">Drawdown</h3>
      <ResponsiveContainer width="100%" height={200}>
        <AreaChart data={chartData} margin={{ top: 5, right: 10, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="ddFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#9C3B2E" stopOpacity={0.05} />
              <stop offset="100%" stopColor="#9C3B2E" stopOpacity={0.35} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="2 4" stroke="#D9D2C2" vertical={false} />
          <XAxis
            dataKey="date"
            tickFormatter={(v) => formatDate(v)}
            tick={{ fontSize: 11, fill: "#2B3A32" }}
            axisLine={{ stroke: "#D9D2C2" }}
            tickLine={false}
            minTickGap={40}
          />
          <YAxis
            tickFormatter={(v) => `${v.toFixed(0)}%`}
            tick={{ fontSize: 11, fill: "#2B3A32" }}
            axisLine={{ stroke: "#D9D2C2" }}
            tickLine={false}
            width={45}
          />
          <Tooltip
            formatter={(value) => [formatPercent(value), "Drawdown"]}
            labelFormatter={(label) => formatDate(label)}
            contentStyle={{
              background: "#FCFAF5",
              border: "1px solid #D9D2C2",
              borderRadius: 0,
              fontSize: 12,
              fontFamily: "'IBM Plex Mono', monospace",
            }}
          />
          <Area
            type="monotone"
            dataKey="Drawdown"
            stroke="#9C3B2E"
            strokeWidth={1.5}
            fill="url(#ddFill)"
            dot={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
