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
import { folioSchema } from "@/features/mutual-funds/schemas";
import { useCreateFolio, useFolios } from "@/features/mutual-funds/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

const FUND_TYPES = ["equity", "debt", "hybrid", "liquid", "elss", "index", "other"];

export default function MutualFundsPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: folios, isLoading, isError } = useFolios(workspaceId);
  const create = useCreateFolio(workspaceId);
  const [showForm, setShowForm] = useState(false);

  const { register, handleSubmit, reset, formState: { errors } } =
    useForm({ resolver: zodResolver(folioSchema) });

  const totalValue = (folios || []).reduce((sum, f) =>
    f.current_value ? sum + parseFloat(f.current_value) : sum, 0);

  const onSubmit = async (data) => {
    await create.mutateAsync(data);
    reset();
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load mutual funds.</div>;

  return (
    <div>
      <PageHeader
        title="Mutual Funds & SIP"
        action={
          <div className="flex gap-2">
            <ExportButton url={`/api/v1/workspaces/${workspaceId}/export/mf-transactions`} filename="mf-transactions.csv" />
            <button onClick={() => setShowForm((v) => !v)} className="rounded bg-primary px-3 py-1.5 text-sm text-white">
              {showForm ? "Cancel" : "Add Folio"}
            </button>
          </div>
        }
      />

      {totalValue > 0 && (
        <div className="mb-6 rounded border bg-white p-4">
          <div className="text-xs text-neutral-500">Total Portfolio Value</div>
          <div className="text-2xl font-semibold"><Money value={totalValue} /></div>
          <div className="text-xs text-neutral-400 mt-1">Only folios with NAV data included</div>
        </div>
      )}

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 rounded border bg-white p-4 shadow-sm">
          <div className="grid grid-cols-2 gap-4 md:grid-cols-3">
            <div>
              <label className="block text-sm font-medium">Fund Name</label>
              <input {...register("fund_name")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              {errors.fund_name && <p className="text-xs text-red-600">{errors.fund_name.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Fund Type</label>
              <select {...register("fund_type")} className="mt-1 w-full rounded border px-2 py-1 text-sm">
                <option value="">Select</option>
                {FUND_TYPES.map((t) => <option key={t} value={t}>{t.toUpperCase()}</option>)}
              </select>
              {errors.fund_type && <p className="text-xs text-red-600">{errors.fund_type.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">AMFI Code</label>
              <input {...register("amfi_code")} className="mt-1 w-full rounded border px-2 py-1 text-sm" placeholder="optional" />
            </div>
            <div>
              <label className="block text-sm font-medium">Folio Number</label>
              <input {...register("folio_number")} className="mt-1 w-full rounded border px-2 py-1 text-sm" placeholder="optional" />
            </div>
          </div>
          <button type="submit" disabled={create.isPending} className="mt-4 rounded bg-primary px-4 py-2 text-sm text-white disabled:opacity-50">
            {create.isPending ? "Saving..." : "Save Folio"}
          </button>
        </form>
      )}

      {folios?.length === 0 ? (
        <EmptyState message="No folios yet. Add your first mutual fund folio." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {(folios || []).map((f) => (
            <Link key={f.id} href={`/mutual-funds/${f.id}`}
              className="block rounded border bg-white p-4 shadow-sm hover:shadow-md transition-shadow">
              <div className="flex items-start justify-between">
                <div>
                  <div className="font-semibold text-neutral-800">{f.fund_name}</div>
                  {f.folio_number && <div className="text-xs text-neutral-500">Folio: {f.folio_number}</div>}
                </div>
                <div className="flex items-center gap-2">
                  <span className="rounded bg-neutral-100 px-2 py-0.5 text-xs uppercase text-neutral-600">{f.fund_type}</span>
                  <StatusBadge status={f.status} />
                </div>
              </div>
              <div className="mt-3 grid grid-cols-2 gap-2 text-sm">
                <div>
                  <span className="text-neutral-500">Units: </span>
                  <span className="font-medium">{f.current_units ? parseFloat(f.current_units).toFixed(3) : "—"}</span>
                </div>
                <div>
                  <span className="text-neutral-500">Value: </span>
                  <span className="font-medium">
                    {f.current_value ? <Money value={f.current_value} /> : <span className="text-neutral-400 text-xs">Add NAV to see</span>}
                  </span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
