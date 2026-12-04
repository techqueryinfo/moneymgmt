"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import ExportButton from "@/components/common/ExportButton";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import EmptyState from "@/components/common/EmptyState";
import { investmentSchema } from "@/features/investments/schemas";
import { useCreateInvestment, useInvestmentSummary, useInvestments } from "@/features/investments/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

const INV_TYPES = ["stock", "fd", "ppf", "nps", "gold", "epf", "bonds", "real_estate", "other"];

export default function InvestmentsPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: investments, isLoading, isError } = useInvestments(workspaceId);
  const { data: summary } = useInvestmentSummary(workspaceId);
  const create = useCreateInvestment(workspaceId);
  const [showForm, setShowForm] = useState(false);

  const { register, handleSubmit, reset, formState: { errors } } =
    useForm({ resolver: zodResolver(investmentSchema) });

  const onSubmit = async (data) => {
    await create.mutateAsync(data);
    reset();
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load investments.</div>;

  return (
    <div>
      <PageHeader
        title="Investments"
        action={
          <div className="flex gap-2">
            <ExportButton url={`/api/v1/workspaces/${workspaceId}/export/investments`} filename="investments.csv" />
            <button onClick={() => setShowForm((v) => !v)} className="rounded bg-primary px-3 py-1.5 text-sm text-white">
              {showForm ? "Cancel" : "Add Investment"}
            </button>
          </div>
        }
      />

      {summary && summary.total_invested > 0 && (
        <div className="mb-6 grid grid-cols-2 gap-4 rounded border bg-white p-4 md:grid-cols-3">
          <div>
            <div className="text-xs text-neutral-500">Total Invested</div>
            <div className="text-xl font-semibold"><Money value={summary.total_invested} /></div>
          </div>
          <div>
            <div className="text-xs text-neutral-500">Current Value</div>
            <div className="text-xl font-semibold"><Money value={summary.total_current_value} /></div>
          </div>
          <div>
            <div className="text-xs text-neutral-500">Gain / Loss</div>
            <div className={`text-xl font-semibold ${parseFloat(summary.total_current_value) >= parseFloat(summary.total_invested) ? "text-positive" : "text-negative"}`}>
              <Money value={parseFloat(summary.total_current_value) - parseFloat(summary.total_invested)} />
            </div>
          </div>
        </div>
      )}

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 rounded border bg-white p-4 shadow-sm">
          <div className="grid grid-cols-2 gap-4 md:grid-cols-3">
            <div>
              <label className="block text-sm font-medium">Name</label>
              <input {...register("investment_name")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              {errors.investment_name && <p className="text-xs text-red-600">{errors.investment_name.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Type</label>
              <select {...register("investment_type")} className="mt-1 w-full rounded border px-2 py-1 text-sm">
                <option value="">Select</option>
                {INV_TYPES.map((t) => <option key={t} value={t}>{t.toUpperCase()}</option>)}
              </select>
              {errors.investment_type && <p className="text-xs text-red-600">{errors.investment_type.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Invested Amount (₹)</label>
              <input {...register("invested_amount")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              {errors.invested_amount && <p className="text-xs text-red-600">{errors.invested_amount.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Purchase Date</label>
              <input type="date" {...register("purchase_date")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              {errors.purchase_date && <p className="text-xs text-red-600">{errors.purchase_date.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Institution</label>
              <input {...register("institution")} className="mt-1 w-full rounded border px-2 py-1 text-sm" placeholder="optional" />
            </div>
            <div>
              <label className="block text-sm font-medium">Interest Rate %</label>
              <input {...register("interest_rate")} className="mt-1 w-full rounded border px-2 py-1 text-sm" placeholder="FD/bonds only" />
            </div>
          </div>
          <button type="submit" disabled={create.isPending} className="mt-4 rounded bg-primary px-4 py-2 text-sm text-white disabled:opacity-50">
            {create.isPending ? "Saving..." : "Save"}
          </button>
        </form>
      )}

      {investments?.length === 0 ? (
        <EmptyState message="No investments yet." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {(investments || []).map((inv) => (
            <Link key={inv.id} href={`/investments/${inv.id}`}
              className="block rounded border bg-white p-4 shadow-sm hover:shadow-md transition-shadow">
              <div className="flex items-start justify-between">
                <div>
                  <div className="font-semibold text-neutral-800">{inv.investment_name}</div>
                  <div className="text-sm text-neutral-500">{inv.institution || inv.investment_type.toUpperCase()}</div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="rounded bg-neutral-100 px-2 py-0.5 text-xs uppercase text-neutral-600">{inv.investment_type}</span>
                  <StatusBadge status={inv.status} />
                </div>
              </div>
              <div className="mt-3 grid grid-cols-2 gap-2 text-sm">
                <div>
                  <span className="text-neutral-500">Invested: </span>
                  <span className="font-medium"><Money value={inv.invested_amount} /></span>
                </div>
                <div>
                  <span className="text-neutral-500">Current: </span>
                  <span className="font-medium"><Money value={inv.current_value} /></span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
