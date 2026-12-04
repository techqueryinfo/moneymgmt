"use client";

import { useState } from "react";
import DataTable from "@/components/common/DataTable";
import Money from "@/components/common/Money";
import MonthSelector from "@/components/common/MonthSelector";
import PageHeader from "@/components/common/PageHeader";
import SummaryCard from "@/components/common/SummaryCard";
import { useCashFlow } from "@/features/reports/hooks";
import { useCategories } from "@/features/categories/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

function thisMonth() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

export default function ReportsPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: categories } = useCategories(workspaceId);
  const [month, setMonth] = useState(thisMonth());
  const anchor = `${month}-15`;
  const { data, isLoading, isError } = useCashFlow(workspaceId, anchor);
  const catName = Object.fromEntries((categories || []).map((c) => [c.id, c.name]));

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load report.</div>;

  const cols = [
    { key: "category_id", header: "Category", render: (r) => catName[r.category_id] || "Category" },
    { key: "total", header: "Spent", render: (r) => <Money value={r.total} /> },
  ];

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title="Cash-Flow Report" action={<MonthSelector month={month} onChange={setMonth} />} />
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <SummaryCard title="Income received" value={data.income_received} />
        <SummaryCard title="Expenses paid" value={data.expenses_paid} />
        <SummaryCard title="Net" value={data.net} />
      </div>
      <div>
        <h2 className="mb-2 font-semibold">By category</h2>
        {data.by_category.length === 0 ? (
          <p className="text-sm text-neutral-500">No expenses in this period.</p>
        ) : (
          <DataTable columns={cols} rows={data.by_category} />
        )}
      </div>
      <p className="text-xs text-neutral-400">CSV export arrives in a later update.</p>
    </div>
  );
}
