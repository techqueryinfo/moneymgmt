"use client";

import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import { useNetWorth } from "@/features/net-worth/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

function Row({ label, value, positive }) {
  return (
    <div className="flex items-center justify-between py-2 border-b last:border-0">
      <span className="text-sm text-neutral-600">{label}</span>
      <span className={`font-medium ${positive === false ? "text-negative" : ""}`}>
        <Money value={value} />
      </span>
    </div>
  );
}

export default function NetWorthPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: nw, isLoading, isError } = useNetWorth(workspaceId);

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load net worth.</div>;
  if (!nw) return null;

  const netPositive = parseFloat(nw.net_worth) >= 0;

  return (
    <div>
      <PageHeader title="Net Worth" />

      <div className={`mb-8 rounded-lg border p-6 text-center ${netPositive ? "bg-green-50 border-green-200" : "bg-red-50 border-red-200"}`}>
        <div className="text-sm text-neutral-500 mb-1">Your Net Worth</div>
        <div className={`text-4xl font-bold ${netPositive ? "text-green-700" : "text-red-700"}`}>
          <Money value={nw.net_worth} />
        </div>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <div className="rounded border bg-white p-4">
          <h3 className="mb-3 font-semibold text-green-700">Assets</h3>
          <Row label="Bank Accounts" value={nw.assets.accounts} />
          <Row label="Mutual Funds" value={nw.assets.mutual_funds} />
          <Row label="Investments" value={nw.assets.investments} />
          <Row label="Savings Goals" value={nw.assets.goals} />
          <div className="mt-3 flex items-center justify-between pt-3 border-t">
            <span className="font-semibold">Total Assets</span>
            <span className="font-bold text-green-700"><Money value={nw.assets.total} /></span>
          </div>
        </div>

        <div className="rounded border bg-white p-4">
          <h3 className="mb-3 font-semibold text-red-700">Liabilities</h3>
          <Row label="Outstanding Loans" value={nw.liabilities.loans} positive={false} />
          <div className="mt-3 flex items-center justify-between pt-3 border-t">
            <span className="font-semibold">Total Liabilities</span>
            <span className="font-bold text-red-700"><Money value={nw.liabilities.total} /></span>
          </div>
        </div>
      </div>
    </div>
  );
}
