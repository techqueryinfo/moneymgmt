"use client";

import { useState } from "react";
import DataTable from "@/components/common/DataTable";
import ExportButton from "@/components/common/ExportButton";
import Money from "@/components/common/Money";
import MonthSelector from "@/components/common/MonthSelector";
import PageHeader from "@/components/common/PageHeader";
import SummaryCard from "@/components/common/SummaryCard";
import {
  useCashFlow,
  useIncomeTrend,
  useInvestmentPortfolio,
  useLoanSummary,
} from "@/features/reports/hooks";
import { useCategories } from "@/features/categories/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

function thisMonth() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

const TABS = [
  { id: "cash-flow", label: "Cash Flow" },
  { id: "trend", label: "Income vs Expenses" },
  { id: "loans", label: "Loan Progress" },
  { id: "investments", label: "Investment Portfolio" },
];

function TabBar({ active, onChange }) {
  return (
    <div className="flex gap-1 border-b mb-6">
      {TABS.map((t) => (
        <button
          key={t.id}
          onClick={() => onChange(t.id)}
          className={`px-4 py-2 text-sm font-medium transition-colors border-b-2 -mb-px ${
            active === t.id
              ? "border-neutral-900 text-neutral-900"
              : "border-transparent text-neutral-500 hover:text-neutral-700"
          }`}
        >
          {t.label}
        </button>
      ))}
    </div>
  );
}

function GainBadge({ value }) {
  const v = parseFloat(value);
  const color = v >= 0 ? "text-green-600" : "text-red-600";
  const sign = v >= 0 ? "+" : "";
  return <span className={`text-sm font-medium ${color}`}>{sign}{v.toFixed(2)}%</span>;
}

function CashFlowTab({ workspaceId }) {
  const { data: categories } = useCategories(workspaceId);
  const [month, setMonth] = useState(thisMonth());
  const anchor = `${month}-15`;
  const { data, isLoading, isError } = useCashFlow(workspaceId, anchor);
  const catName = Object.fromEntries((categories || []).map((c) => [c.id, c.name]));

  if (isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-red-500">Failed to load report.</div>;

  const cols = [
    { key: "category_id", header: "Category", render: (r) => catName[r.category_id] || "—" },
    { key: "total", header: "Spent", render: (r) => <Money value={r.total} /> },
  ];

  return (
    <div className="flex flex-col gap-6">
      <div className="flex justify-end">
        <MonthSelector month={month} onChange={setMonth} />
      </div>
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
    </div>
  );
}

function TrendTab({ workspaceId }) {
  const [months, setMonths] = useState(6);
  const { data, isLoading, isError } = useIncomeTrend(workspaceId, months);

  if (isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-red-500">Failed to load trend.</div>;

  const items = data?.months || [];
  const maxVal = Math.max(...items.flatMap((m) => [parseFloat(m.income), parseFloat(m.expenses)]), 1);

  return (
    <div className="flex flex-col gap-6">
      <div className="flex gap-2 items-center justify-end">
        <ExportButton url={`/api/v1/workspaces/${workspaceId}/export/income-trend?months=${months}`} filename="income-expense-trend.csv" />
        <span className="text-sm text-neutral-500">Last</span>
        {[3, 6, 12].map((n) => (
          <button
            key={n}
            onClick={() => setMonths(n)}
            className={`rounded px-2 py-1 text-sm transition-colors ${
              months === n ? "bg-neutral-900 text-white" : "bg-neutral-100 text-neutral-600 hover:bg-neutral-200"
            }`}
          >
            {n}m
          </button>
        ))}
      </div>
      <div className="rounded border bg-white overflow-auto">
        <table className="min-w-full text-sm">
          <thead>
            <tr className="border-b bg-neutral-50">
              <th className="px-4 py-2 text-left font-medium text-neutral-600">Month</th>
              <th className="px-4 py-2 text-right font-medium text-green-700">Income</th>
              <th className="px-4 py-2 text-right font-medium text-red-600">Expenses</th>
              <th className="px-4 py-2 text-right font-medium text-neutral-600">Net</th>
              <th className="px-4 py-2 text-left font-medium text-neutral-500">Bar</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {items.map((m) => {
              const inc = parseFloat(m.income);
              const exp = parseFloat(m.expenses);
              const net = parseFloat(m.net);
              return (
                <tr key={m.month} className="hover:bg-neutral-50">
                  <td className="px-4 py-2 font-medium">{m.month}</td>
                  <td className="px-4 py-2 text-right text-green-700"><Money value={m.income} /></td>
                  <td className="px-4 py-2 text-right text-red-600"><Money value={m.expenses} /></td>
                  <td className={`px-4 py-2 text-right font-medium ${net >= 0 ? "text-green-700" : "text-red-600"}`}>
                    <Money value={m.net} />
                  </td>
                  <td className="px-4 py-2 w-48">
                    <div className="flex flex-col gap-0.5">
                      <div className="h-2 rounded bg-green-200" style={{ width: `${(inc / maxVal) * 100}%` }} />
                      <div className="h-2 rounded bg-red-200" style={{ width: `${(exp / maxVal) * 100}%` }} />
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function LoansTab({ workspaceId }) {
  const { data, isLoading, isError } = useLoanSummary(workspaceId);

  if (isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-red-500">Failed to load loan summary.</div>;

  const loans = data?.loans || [];

  return (
    <div className="flex flex-col gap-6">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <SummaryCard title="Total outstanding" value={data.total_outstanding} />
        <SummaryCard title="Total interest paid" value={data.total_interest_paid} />
      </div>
      {loans.length === 0 ? (
        <p className="text-sm text-neutral-500">No loans recorded.</p>
      ) : (
        <div className="flex flex-col gap-4">
          {loans.map((loan) => {
            const pct = parseFloat(loan.repayment_pct);
            return (
              <div key={loan.loan_id} className="rounded border bg-white p-4">
                <div className="flex items-start justify-between mb-3">
                  <div>
                    <p className="font-semibold text-neutral-900">{loan.loan_name}</p>
                    <p className="text-xs text-neutral-500">{loan.lender} · {loan.loan_type}</p>
                  </div>
                  <span className={`rounded px-2 py-0.5 text-xs font-medium ${
                    loan.status === "active" ? "bg-blue-100 text-blue-700" : "bg-neutral-100 text-neutral-500"
                  }`}>{loan.status}</span>
                </div>
                <div className="mb-3">
                  <div className="flex justify-between text-xs text-neutral-500 mb-1">
                    <span>{pct.toFixed(1)}% repaid</span>
                    <span><Money value={loan.total_principal_repaid} /> of <Money value={loan.original_principal} /></span>
                  </div>
                  <div className="h-2 w-full rounded bg-neutral-100 overflow-hidden">
                    <div className="h-full rounded bg-blue-500 transition-all" style={{ width: `${Math.min(pct, 100)}%` }} />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2 text-sm md:grid-cols-4">
                  <div>
                    <p className="text-xs text-neutral-500">Outstanding</p>
                    <p className="font-medium"><Money value={loan.outstanding_principal} /></p>
                  </div>
                  <div>
                    <p className="text-xs text-neutral-500">Principal paid</p>
                    <p className="font-medium"><Money value={loan.principal_paid} /></p>
                  </div>
                  <div>
                    <p className="text-xs text-neutral-500">Interest paid</p>
                    <p className="font-medium text-orange-600"><Money value={loan.interest_paid} /></p>
                  </div>
                  <div>
                    <p className="text-xs text-neutral-500">Prepaid</p>
                    <p className="font-medium"><Money value={loan.prepaid_principal} /></p>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

function InvestmentsTab({ workspaceId }) {
  const { data, isLoading, isError } = useInvestmentPortfolio(workspaceId);

  if (isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-red-500">Failed to load portfolio.</div>;

  const byType = data?.by_type || [];

  const TYPE_LABELS = {
    fd: "Fixed Deposit",
    ppf: "PPF",
    nps: "NPS",
    epf: "EPF",
    gold: "Gold",
    bonds: "Bonds",
    stock: "Stocks",
    real_estate: "Real Estate",
    mutual_fund: "Mutual Funds",
    other: "Other",
  };

  return (
    <div className="flex flex-col gap-6">
      <div className="flex justify-end">
        <ExportButton url={`/api/v1/workspaces/${workspaceId}/export/investment-portfolio`} filename="investment-portfolio.csv" />
      </div>
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <SummaryCard title="Total invested" value={data.total_invested} />
        <SummaryCard title="Current value" value={data.total_current_value} />
        <div className="rounded border bg-white p-4">
          <p className="text-sm text-neutral-500">Total gain/loss</p>
          <p className={`text-xl font-bold mt-1 ${parseFloat(data.total_gain_loss) >= 0 ? "text-green-600" : "text-red-600"}`}>
            <Money value={data.total_gain_loss} />
          </p>
          <GainBadge value={data.total_gain_pct} />
        </div>
      </div>
      {byType.length === 0 ? (
        <p className="text-sm text-neutral-500">No investments recorded.</p>
      ) : (
        <div className="rounded border bg-white overflow-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="border-b bg-neutral-50">
                <th className="px-4 py-2 text-left font-medium text-neutral-600">Type</th>
                <th className="px-4 py-2 text-right font-medium text-neutral-600">Count</th>
                <th className="px-4 py-2 text-right font-medium text-neutral-600">Invested</th>
                <th className="px-4 py-2 text-right font-medium text-neutral-600">Current Value</th>
                <th className="px-4 py-2 text-right font-medium text-neutral-600">Gain/Loss</th>
                <th className="px-4 py-2 text-right font-medium text-neutral-600">Return</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {byType.map((t) => {
                const gain = parseFloat(t.gain_loss);
                return (
                  <tr key={t.investment_type} className="hover:bg-neutral-50">
                    <td className="px-4 py-2 font-medium">{TYPE_LABELS[t.investment_type] || t.investment_type}</td>
                    <td className="px-4 py-2 text-right text-neutral-500">{t.count}</td>
                    <td className="px-4 py-2 text-right"><Money value={t.total_invested} /></td>
                    <td className="px-4 py-2 text-right"><Money value={t.total_current_value} /></td>
                    <td className={`px-4 py-2 text-right font-medium ${gain >= 0 ? "text-green-600" : "text-red-600"}`}>
                      <Money value={t.gain_loss} />
                    </td>
                    <td className="px-4 py-2 text-right"><GainBadge value={t.gain_pct} /></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default function ReportsPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const [tab, setTab] = useState("cash-flow");

  if (wsLoading) return <div className="text-neutral-500">Loading...</div>;

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Reports" />
      <TabBar active={tab} onChange={setTab} />
      {tab === "cash-flow" && <CashFlowTab workspaceId={workspaceId} />}
      {tab === "trend" && <TrendTab workspaceId={workspaceId} />}
      {tab === "loans" && <LoansTab workspaceId={workspaceId} />}
      {tab === "investments" && <InvestmentsTab workspaceId={workspaceId} />}
    </div>
  );
}
