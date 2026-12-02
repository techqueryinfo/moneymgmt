"use client";

import { useEffect, useState } from "react";
import CategoryPieChart from "@/components/charts/CategoryPieChart";
import IncomeExpenseChart from "@/components/charts/IncomeExpenseChart";
import DataTable from "@/components/common/DataTable";
import Money from "@/components/common/Money";
import MonthSelector from "@/components/common/MonthSelector";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import SummaryCard from "@/components/common/SummaryCard";
import { useDashboard } from "@/features/dashboard/hooks";
import { useCategories } from "@/features/categories/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

function thisMonth() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

export default function DashboardPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: categories } = useCategories(workspaceId);
  const [month, setMonth] = useState(thisMonth());
  const [reserve, setReserve] = useState("0");

  useEffect(() => {
    const saved = typeof window !== "undefined" ? window.localStorage.getItem("fmm_reserve") : null;
    if (saved) setReserve(saved);
  }, []);

  const onReserve = (v) => {
    setReserve(v);
    if (typeof window !== "undefined") window.localStorage.setItem("fmm_reserve", v);
  };

  const { data, isLoading, isError } = useDashboard(workspaceId, month, reserve || "0");
  const catName = Object.fromEntries((categories || []).map((c) => [c.id, c.name]));

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load dashboard.</div>;

  const sts = data.safe_to_spend;

  const recentCols = [
    { key: "date", header: "Date" },
    { key: "kind", header: "Kind" },
    { key: "label", header: "Detail" },
    { key: "amount", header: "Amount", render: (r) => <Money value={r.amount} /> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
  ];

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title="Dashboard" action={<MonthSelector month={month} onChange={setMonth} />} />

      <div className="grid grid-cols-2 gap-4 md:grid-cols-5">
        <SummaryCard title="Income" value={data.income_received} />
        <SummaryCard title="Expenses" value={data.expenses_paid} />
        <SummaryCard title="Net" value={data.net} />
        <SummaryCard title="Balances" value={data.balances_total} />
        <SummaryCard title="Safe to spend" value={sts.insufficient_data ? null : sts.safe_to_spend} money={!sts.insufficient_data}>
          {sts.insufficient_data ? (
            <p className="mt-1 text-xs text-neutral-500">Add your account balance and upcoming commitments to calculate</p>
          ) : (
            <p className="mt-1 text-xs text-neutral-500">
              cash <Money value={sts.available_cash} /> + upcoming <Money value={sts.upcoming_income} /> − committed{" "}
              <Money value={sts.committed_out} /> − reserve <Money value={sts.reserve} />. Excludes planned savings.
            </p>
          )}
        </SummaryCard>
      </div>

      <div className="flex items-center gap-2">
        <label className="text-sm text-neutral-600">Reserve:</label>
        <input value={reserve} onChange={(e) => onReserve(e.target.value)} className="w-32 rounded border p-1 text-sm" />
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <IncomeExpenseChart income={data.income_received} expenses={data.expenses_paid} />
        <CategoryPieChart data={data.expense_by_category} nameFor={(id) => catName[id] || "Category"} />
      </div>

      <div>
        <h2 className="mb-2 font-semibold">Recent activity</h2>
        {data.recent.length === 0 ? (
          <p className="text-sm text-neutral-500">No activity yet.</p>
        ) : (
          <DataTable columns={recentCols} rows={data.recent} />
        )}
      </div>
    </div>
  );
}
