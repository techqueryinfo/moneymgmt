"use client";

import { use } from "react";
import Link from "next/link";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import { useMemberSummary, useFamilyMembers } from "@/features/family/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

function SummaryCard({ title, value, subtitle, color }) {
  return (
    <div className="rounded border bg-white p-4">
      <p className="text-sm text-neutral-500">{title}</p>
      <p className={`text-xl font-bold mt-1 ${color || "text-neutral-900"}`}>
        <Money value={value} />
      </p>
      {subtitle && <p className="text-xs text-neutral-400 mt-0.5">{subtitle}</p>}
    </div>
  );
}

function Section({ title, children }) {
  return (
    <div>
      <h2 className="mb-3 text-base font-semibold text-neutral-800">{title}</h2>
      {children}
    </div>
  );
}

export default function MemberDetailPage({ params }) {
  const { id } = use(params);
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: members } = useFamilyMembers(workspaceId);
  const { data: summary, isLoading, isError } = useMemberSummary(workspaceId, id);

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-red-500">Failed to load member summary.</div>;

  const member = (members || []).find((m) => m.id === id);
  const net = parseFloat(summary.net);
  const gainLoss = parseFloat(summary.investments.total_current_value) - parseFloat(summary.investments.total_invested);

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title={member ? `${member.name}${member.relation ? ` (${member.relation})` : ""}` : "Member"}
        action={
          <Link href="/family" className="rounded border px-3 py-1.5 text-sm text-neutral-600 hover:bg-neutral-50">
            Back to Family
          </Link>
        }
      />

      {/* Overview cards */}
      <Section title="Financial Overview">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 md:grid-cols-3">
          <SummaryCard title="Income received" value={summary.income_received} color="text-green-700" />
          <SummaryCard title="Expenses paid" value={summary.expenses_paid} color="text-red-600" />
          <SummaryCard
            title="Net (income − expenses)"
            value={summary.net}
            color={net >= 0 ? "text-green-700" : "text-red-600"}
          />
        </div>
      </Section>

      {/* Loans */}
      {summary.loans.total_outstanding > 0 && (
        <Section title="Active Loans">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <SummaryCard
              title="Total outstanding"
              value={summary.loans.total_outstanding}
              color="text-orange-600"
            />
          </div>
          {summary.loans.items.length > 0 && (
            <div className="mt-3 rounded border bg-white overflow-auto">
              <table className="min-w-full text-sm">
                <thead>
                  <tr className="border-b bg-neutral-50">
                    <th className="px-4 py-2 text-left font-medium text-neutral-600">Loan</th>
                    <th className="px-4 py-2 text-left font-medium text-neutral-600">Lender</th>
                    <th className="px-4 py-2 text-right font-medium text-neutral-600">Outstanding</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {summary.loans.items.map((loan) => (
                    <tr key={loan.loan_id} className="hover:bg-neutral-50">
                      <td className="px-4 py-2 font-medium">{loan.loan_name}</td>
                      <td className="px-4 py-2 text-neutral-500">{loan.lender}</td>
                      <td className="px-4 py-2 text-right text-orange-600 font-medium">
                        <Money value={loan.outstanding_principal} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Section>
      )}

      {/* Investments */}
      {summary.investments.items.length > 0 && (
        <Section title="Investments">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 mb-3">
            <SummaryCard title="Total invested" value={summary.investments.total_invested} />
            <SummaryCard title="Current value" value={summary.investments.total_current_value} />
            <SummaryCard
              title="Gain / Loss"
              value={gainLoss}
              color={gainLoss >= 0 ? "text-green-700" : "text-red-600"}
            />
          </div>
          <div className="rounded border bg-white overflow-auto">
            <table className="min-w-full text-sm">
              <thead>
                <tr className="border-b bg-neutral-50">
                  <th className="px-4 py-2 text-left font-medium text-neutral-600">Name</th>
                  <th className="px-4 py-2 text-left font-medium text-neutral-600">Type</th>
                  <th className="px-4 py-2 text-right font-medium text-neutral-600">Invested</th>
                  <th className="px-4 py-2 text-right font-medium text-neutral-600">Current Value</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {summary.investments.items.map((inv) => (
                  <tr key={inv.investment_id} className="hover:bg-neutral-50">
                    <td className="px-4 py-2 font-medium">{inv.investment_name}</td>
                    <td className="px-4 py-2 text-neutral-500 uppercase text-xs">{inv.investment_type}</td>
                    <td className="px-4 py-2 text-right"><Money value={inv.invested_amount} /></td>
                    <td className="px-4 py-2 text-right"><Money value={inv.current_value} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Section>
      )}

      {/* Mutual Funds */}
      {summary.mutual_funds.folio_count > 0 && (
        <Section title="Mutual Funds">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="rounded border bg-white p-4">
              <p className="text-sm text-neutral-500">Active Folios</p>
              <p className="text-xl font-bold mt-1">{summary.mutual_funds.folio_count}</p>
            </div>
            <SummaryCard title="Current portfolio value" value={summary.mutual_funds.total_current_value} />
          </div>
        </Section>
      )}

      {/* Savings Goals */}
      {summary.savings_goals.length > 0 && (
        <Section title="Savings Goals">
          <div className="flex flex-col gap-3">
            {summary.savings_goals.map((goal) => {
              const pct = goal.target_amount > 0
                ? (parseFloat(goal.saved_amount) / parseFloat(goal.target_amount)) * 100
                : 0;
              return (
                <div key={goal.goal_id} className="rounded border bg-white p-4">
                  <div className="flex items-start justify-between mb-2">
                    <p className="font-semibold text-neutral-900">{goal.goal_name}</p>
                    {goal.target_date && (
                      <p className="text-xs text-neutral-500">Target: {goal.target_date}</p>
                    )}
                  </div>
                  <div className="flex justify-between text-xs text-neutral-500 mb-1">
                    <span>{pct.toFixed(1)}% saved</span>
                    <span><Money value={goal.saved_amount} /> of <Money value={goal.target_amount} /></span>
                  </div>
                  <div className="h-2 w-full rounded bg-neutral-100 overflow-hidden">
                    <div
                      className="h-full rounded bg-green-500 transition-all"
                      style={{ width: `${Math.min(pct, 100)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </Section>
      )}

      {/* Empty state */}
      {summary.loans.total_outstanding === 0 &&
        summary.investments.items.length === 0 &&
        summary.mutual_funds.folio_count === 0 &&
        summary.savings_goals.length === 0 && (
          <div className="rounded border bg-neutral-50 p-8 text-center text-neutral-500">
            No assets or liabilities recorded for this member yet.
          </div>
        )}
    </div>
  );
}
