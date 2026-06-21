import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  Line,
  ComposedChart,
} from "recharts";
import { formatINR, formatDate } from "../lib/format";

export default function EquityCurveChart({ data }) {
  const chartData = data.map((d) => ({
    date: d.date,
    Portfolio: d.portfolio_value,
    Benchmark: d.benchmark_value,
  }));

  return (
    <div className="bg-panel border border-rule p-5">
      <h3 className="font-serif text-base text-ink mb-4">Equity Curve</h3>
      <ResponsiveContainer width="100%" height={340}>
        <ComposedChart data={chartData} margin={{ top: 5, right: 10, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="portfolioFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#9C6B1F" stopOpacity={0.18} />
              <stop offset="100%" stopColor="#9C6B1F" stopOpacity={0} />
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
            tickFormatter={(v) => `₹${(v / 100000).toFixed(1)}L`}
            tick={{ fontSize: 11, fill: "#2B3A32" }}
            axisLine={{ stroke: "#D9D2C2" }}
            tickLine={false}
            width={60}
          />
          <Tooltip
            formatter={(value, name) => [formatINR(value), name]}
            labelFormatter={(label) => formatDate(label)}
            contentStyle={{
              background: "#FCFAF5",
              border: "1px solid #D9D2C2",
              borderRadius: 0,
              fontSize: 12,
              fontFamily: "'IBM Plex Mono', monospace",
            }}
          />
          <Legend wrapperStyle={{ fontSize: 12, fontFamily: "Inter" }} />
          <Area
            type="monotone"
            dataKey="Portfolio"
            stroke="#9C6B1F"
            strokeWidth={2}
            fill="url(#portfolioFill)"
            dot={false}
          />
          {chartData.some((d) => d.Benchmark !== null && d.Benchmark !== undefined) && (
            <Line
              type="monotone"
              dataKey="Benchmark"
              stroke="#2B3A32"
              strokeWidth={1.5}
              strokeDasharray="4 3"
              dot={false}
            />
          )}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
