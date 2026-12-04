"use client";

import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import { useSpendingInsights } from "@/features/insights/hooks";
import { useCategories } from "@/features/categories/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

function StatCard({ title, children, highlight }) {
  return (
    <div className={`rounded border p-4 ${highlight ? "border-orange-300 bg-orange-50" : "bg-white"}`}>
      <p className="text-xs text-neutral-500 mb-1">{title}</p>
      {children}
    </div>
  );
}

function TrendBar({ income, expenses, maxVal }) {
  const incPct = maxVal > 0 ? (parseFloat(income) / maxVal) * 100 : 0;
  const expPct = maxVal > 0 ? (parseFloat(expenses) / maxVal) * 100 : 0;
  return (
    <div className="flex flex-col gap-0.5 w-24">
      <div className="h-2 rounded bg-green-200" style={{ width: `${incPct}%` }} />
      <div className="h-2 rounded bg-red-200" style={{ width: `${expPct}%` }} />
    </div>
  );
}

export default function InsightsPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data, isLoading, isError } = useSpendingInsights(workspaceId);
  const { data: categories } = useCategories(workspaceId);

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-red-500">Failed to load insights.</div>;

  const catName = Object.fromEntries((categories || []).map((c) => [c.id, c.name]));
  const mom = parseFloat(data.mom_change_pct);
  const savingsRate = parseFloat(data.savings_rate);
  const trend = data.trend || [];
  const maxVal = Math.max(...trend.flatMap((t) => [parseFloat(t.income), parseFloat(t.expenses)]), 1);

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title="Spending Insights" />

      {data.unusual_spend_flag && (
        <div className="rounded border border-orange-300 bg-orange-50 px-4 py-3 text-sm text-orange-800">
          Heads up: This month's spending is significantly higher than your 5-month average.
        </div>
      )}

      {/* Key metrics */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <StatCard title={`${data.current_month} income`}>
          <p className="text-xl font-bold text-green-700"><Money value={data.current_income} /></p>
        </StatCard>
        <StatCard title={`${data.current_month} expenses`} highlight={data.unusual_spend_flag}>
          <p className="text-xl font-bold text-red-600"><Money value={data.current_expenses} /></p>
        </StatCard>
        <StatCard title="Savings rate">
          <p className={`text-xl font-bold ${savingsRate >= 0 ? "text-green-700" : "text-red-600"}`}>
            {savingsRate.toFixed(1)}%
          </p>
        </StatCard>
        <StatCard title="vs. last month">
          <p className={`text-xl font-bold ${mom <= 0 ? "text-green-700" : "text-red-600"}`}>
            {mom > 0 ? "+" : ""}{mom.toFixed(1)}%
          </p>
          <p className="text-xs text-neutral-400">expense change</p>
        </StatCard>
      </div>

      {/* Top categories */}
      {data.top_categories.length > 0 && (
        <div>
          <h2 className="mb-3 text-base font-semibold">Top Spending Categories This Month</h2>
          <div className="rounded border bg-white overflow-auto">
            <table className="min-w-full text-sm">
              <thead>
                <tr className="border-b bg-neutral-50">
                  <th className="px-4 py-2 text-left font-medium text-neutral-600">Category</th>
                  <th className="px-4 py-2 text-right font-medium text-neutral-600">Spent</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {data.top_categories.map((cat, i) => (
                  <tr key={cat.category_id} className="hover:bg-neutral-50">
                    <td className="px-4 py-2 font-medium">
                      <span className="mr-2 text-neutral-400">#{i + 1}</span>
                      {catName[cat.category_id] || cat.category_id.slice(0, 8)}
                    </td>
                    <td className="px-4 py-2 text-right font-medium text-red-600">
                      <Money value={cat.total} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* 6-month trend */}
      <div>
        <h2 className="mb-3 text-base font-semibold">6-Month Trend</h2>
        <div className="rounded border bg-white overflow-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="border-b bg-neutral-50">
                <th className="px-4 py-2 text-left font-medium text-neutral-600">Month</th>
                <th className="px-4 py-2 text-right font-medium text-green-700">Income</th>
                <th className="px-4 py-2 text-right font-medium text-red-600">Expenses</th>
                <th className="px-4 py-2 text-right font-medium text-neutral-600">Savings</th>
                <th className="px-4 py-2 text-right font-medium text-neutral-600">Rate</th>
                <th className="px-4 py-2 text-left font-medium text-neutral-500">Bar</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {trend.map((t) => {
                const savings = parseFloat(t.savings);
                const rate = parseFloat(t.savings_rate);
                return (
                  <tr key={t.month} className="hover:bg-neutral-50">
                    <td className="px-4 py-2 font-medium">{t.month}</td>
                    <td className="px-4 py-2 text-right text-green-700"><Money value={t.income} /></td>
                    <td className="px-4 py-2 text-right text-red-600"><Money value={t.expenses} /></td>
                    <td className={`px-4 py-2 text-right font-medium ${savings >= 0 ? "text-green-700" : "text-red-600"}`}>
                      <Money value={t.savings} />
                    </td>
                    <td className={`px-4 py-2 text-right text-sm ${rate >= 0 ? "text-green-600" : "text-red-600"}`}>
                      {rate.toFixed(1)}%
                    </td>
                    <td className="px-4 py-2">
                      <TrendBar income={t.income} expenses={t.expenses} maxVal={maxVal} />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
