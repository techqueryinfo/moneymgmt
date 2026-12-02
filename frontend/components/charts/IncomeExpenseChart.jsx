"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function IncomeExpenseChart({ income, expenses }) {
  const data = [
    { name: "Income", amount: Number(income || 0) },
    { name: "Expenses", amount: Number(expenses || 0) },
  ];
  return (
    <div className="h-64 w-full rounded border bg-white p-4">
      <p className="mb-2 text-sm font-medium">Income vs Expenses</p>
      <ResponsiveContainer width="100%" height="85%">
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="name" />
          <YAxis />
          <Tooltip />
          <Bar dataKey="amount" fill="#16a34a" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
