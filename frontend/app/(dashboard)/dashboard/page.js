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

const EVENT_STYLES = {
  emi_due:             { label: "EMI",      bg: "bg-blue-100",   text: "text-blue-700" },
  insurance_premium:   { label: "Insurance", bg: "bg-purple-100", text: "text-purple-700" },
  sip_installment:     { label: "SIP",      bg: "bg-green-100",  text: "text-green-700" },
  goal_target:         { label: "Goal",     bg: "bg-orange-100", text: "text-orange-700" },
  investment_maturity: { label: "Maturity", bg: "bg-teal-100",   text: "text-teal-700" },
};

function DaysPill({ daysUntil }) {
  if (daysUntil === 0) return <span className="text-xs font-medium text-green-700">Today</span>;
  if (daysUntil < 0) return <span className="text-xs font-medium text-red-600">{Math.abs(daysUntil)}d overdue</span>;
  if (daysUntil <= 7) return <span className="text-xs font-medium text-amber-600">in {daysUntil}d</span>;
  return <span className="text-xs text-neutral-400">in {daysUntil}d</span>;
}

function UpcomingEventsWidget({ events }) {
  if (!events || events.length === 0) {
    return (
      <div className="rounded border bg-white p-4">
        <h3 className="mb-3 text-sm font-semibold text-neutral-700">Upcoming Events</h3>
        <p className="text-sm text-neutral-400">No events in the next 30 days.</p>
      </div>
    );
  }
  return (
    <div className="rounded border bg-white p-4">
      <h3 className="mb-3 text-sm font-semibold text-neutral-700">Upcoming Events</h3>
      <div className="flex flex-col divide-y">
        {events.map((e, i) => {
          const style = EVENT_STYLES[e.event_type] || { label: e.event_type, bg: "bg-neutral-100", text: "text-neutral-600" };
          return (
            <div key={i} className="flex items-center justify-between py-2">
              <div className="flex items-center gap-2">
                <span className={`rounded px-1.5 py-0.5 text-xs font-medium ${style.bg} ${style.text}`}>{style.label}</span>
                <span className="text-sm text-neutral-800">{e.name}</span>
              </div>
              <div className="flex items-center gap-3 text-sm">
                {e.amount && <Money value={e.amount} className="text-neutral-600" />}
                <DaysPill daysUntil={e.days_until} />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function NetWorthWidget({ data }) {
  if (!data) return null;
  const nw = parseFloat(data.net_worth);
  return (
    <div className="rounded border bg-white p-4">
      <h3 className="mb-3 text-sm font-semibold text-neutral-700">Net Worth</h3>
      <p className={`text-2xl font-bold ${nw >= 0 ? "text-neutral-900" : "text-red-600"}`}>
        <Money value={data.net_worth} />
      </p>
      <div className="mt-3 flex gap-4 text-sm">
        <div>
          <p className="text-xs text-neutral-500">Assets</p>
          <p className="font-medium text-green-700"><Money value={data.total_assets} /></p>
        </div>
        <div>
          <p className="text-xs text-neutral-500">Liabilities</p>
          <p className="font-medium text-red-600"><Money value={data.total_liabilities} /></p>
        </div>
      </div>
    </div>
  );
}

function LoansWidget({ data }) {
  if (!data) return null;
  const loans = data.loans || [];
  return (
    <div className="rounded border bg-white p-4">
      <h3 className="mb-3 text-sm font-semibold text-neutral-700">Loans Outstanding</h3>
      <p className="text-2xl font-bold text-red-600"><Money value={data.total_outstanding} /></p>
      {loans.length === 0 ? (
        <p className="mt-3 text-sm text-neutral-400">No active loans.</p>
      ) : (
        <div className="mt-3 flex flex-col gap-2">
          {loans.map((l) => {
            const pct = parseFloat(l.original_principal) > 0
              ? Math.min(100, ((parseFloat(l.original_principal) - parseFloat(l.outstanding_principal)) / parseFloat(l.original_principal)) * 100)
              : 0;
            return (
              <div key={l.loan_id}>
                <div className="flex justify-between text-xs mb-0.5">
                  <span className="text-neutral-700 font-medium">{l.loan_name}</span>
                  <Money value={l.outstanding_principal} className="text-neutral-500" />
                </div>
                <div className="h-1.5 w-full rounded bg-neutral-100 overflow-hidden">
                  <div className="h-full rounded bg-blue-400" style={{ width: `${pct}%` }} />
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

function InvestmentWidget({ data }) {
  if (!data) return null;
  const gain = parseFloat(data.total_gain_loss);
  const pct = parseFloat(data.total_gain_pct);
  const hasData = parseFloat(data.total_invested) > 0;
  return (
    <div className="rounded border bg-white p-4">
      <h3 className="mb-3 text-sm font-semibold text-neutral-700">Investments</h3>
      {!hasData ? (
        <p className="text-sm text-neutral-400">No investments recorded.</p>
      ) : (
        <>
          <p className="text-2xl font-bold text-neutral-900"><Money value={data.total_current_value} /></p>
          <div className="mt-3 flex gap-4 text-sm">
            <div>
              <p className="text-xs text-neutral-500">Invested</p>
              <p className="font-medium"><Money value={data.total_invested} /></p>
            </div>
            <div>
              <p className="text-xs text-neutral-500">Gain/Loss</p>
              <p className={`font-medium ${gain >= 0 ? "text-green-600" : "text-red-600"}`}>
                <Money value={data.total_gain_loss} />
                {" "}
                <span className="text-xs">({gain >= 0 ? "+" : ""}{pct.toFixed(2)}%)</span>
              </p>
            </div>
          </div>
        </>
      )}
    </div>
  );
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
  if (!data) return <div className="text-neutral-500">No workspace found. Please create a workspace first.</div>;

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

      {/* New widgets row */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
        <NetWorthWidget data={data.net_worth} />
        <LoansWidget data={data.loans_widget} />
        <InvestmentWidget data={data.investment_widget} />
        <UpcomingEventsWidget events={data.upcoming_events} />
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
