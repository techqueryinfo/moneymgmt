"use client";

import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

const COLORS = ["#16a34a", "#d97706", "#dc2626", "#2563eb", "#7c3aed", "#0891b2", "#ca8a04"];

export default function CategoryPieChart({ data, nameFor }) {
  const chart = (data || []).map((d) => ({ name: nameFor(d.category_id), value: Number(d.total) }));
  return (
    <div className="h-64 w-full rounded border bg-white p-4">
      <p className="mb-2 text-sm font-medium">Expense Breakdown</p>
      {chart.length === 0 ? (
        <p className="text-sm text-neutral-500">No expenses this month.</p>
      ) : (
        <ResponsiveContainer width="100%" height="85%">
          <PieChart>
            <Pie data={chart} dataKey="value" nameKey="name" outerRadius={80} label>
              {chart.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
            </Pie>
            <Tooltip />
          </PieChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
