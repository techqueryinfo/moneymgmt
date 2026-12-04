"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import Link from "next/link";
import DataTable from "@/components/common/DataTable";
import EmptyState from "@/components/common/EmptyState";
import ExportButton from "@/components/common/ExportButton";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import { loanSchema } from "@/features/loans/schemas";
import { useLoans, useCreateLoan } from "@/features/loans/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

const LOAN_TYPES = [
  "home", "car", "personal", "education", "gold", "two_wheeler", "other"
];

function emiPreview(principal, rate, tenure) {
  const p = parseFloat(principal);
  const r = parseFloat(rate) / 12 / 100;
  const n = parseInt(tenure);
  if (!p || !n || isNaN(r)) return null;
  if (r === 0) return (p / n).toFixed(2);
  const factor = Math.pow(1 + r, n);
  return ((p * r * factor) / (factor - 1)).toFixed(2);
}

export default function LoansPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const [statusFilter, setStatusFilter] = useState("");
  const { data: loans, isLoading, isError } = useLoans(workspaceId, statusFilter || undefined);
  const create = useCreateLoan(workspaceId);
  const [showForm, setShowForm] = useState(false);

  const { register, handleSubmit, reset, watch, formState: { errors } } =
    useForm({ resolver: zodResolver(loanSchema) });

  const watchedPrincipal = watch("original_principal");
  const watchedRate = watch("current_rate");
  const watchedTenure = watch("tenure_months");
  const previewEmi = emiPreview(watchedPrincipal, watchedRate, watchedTenure);

  const onSubmit = async (data) => {
    await create.mutateAsync({
      ...data,
      tenure_months: parseInt(data.tenure_months),
    });
    reset();
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load loans.</div>;

  const columns = [
    { key: "loan_name", header: "Loan Name", render: (r) => (
      <Link href={`/loans/${r.id}`} className="font-medium text-blue-600 hover:underline">
        {r.loan_name}
      </Link>
    )},
    { key: "lender", header: "Lender" },
    { key: "loan_type", header: "Type", render: (r) => r.loan_type.replace("_", " ") },
    { key: "emi_amount", header: "EMI", render: (r) => r.emi_amount ? <Money value={r.emi_amount} /> : "—" },
    { key: "outstanding_principal", header: "Outstanding", render: (r) => <Money value={r.outstanding_principal} /> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
  ];

  return (
    <div>
      <PageHeader
        title="Loans & EMI"
        action={
          <div className="flex items-center gap-3">
            <ExportButton url={`/api/v1/workspaces/${workspaceId}/export/loan-payments`} filename="loan-payments.csv" />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded border px-2 py-1 text-sm"
            >
              <option value="">All</option>
              <option value="active">Active</option>
              <option value="closed">Closed</option>
            </select>
            <button
              onClick={() => setShowForm((v) => !v)}
              className="rounded bg-primary px-3 py-1.5 text-sm text-white"
            >
              {showForm ? "Cancel" : "Add Loan"}
            </button>
          </div>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 rounded border bg-white p-4 shadow-sm">
          <div className="grid grid-cols-2 gap-4 md:grid-cols-3">
            <div>
              <label className="block text-sm font-medium">Lender</label>
              <input {...register("lender")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              {errors.lender && <p className="text-xs text-red-600">{errors.lender.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Loan Name</label>
              <input {...register("loan_name")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              {errors.loan_name && <p className="text-xs text-red-600">{errors.loan_name.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Type</label>
              <select {...register("loan_type")} className="mt-1 w-full rounded border px-2 py-1 text-sm">
                <option value="">Select</option>
                {LOAN_TYPES.map((t) => <option key={t} value={t}>{t.replace("_", " ")}</option>)}
              </select>
              {errors.loan_type && <p className="text-xs text-red-600">{errors.loan_type.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Principal (₹)</label>
              <input {...register("original_principal")} className="mt-1 w-full rounded border px-2 py-1 text-sm" placeholder="1000000" />
              {errors.original_principal && <p className="text-xs text-red-600">{errors.original_principal.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Annual Rate (%)</label>
              <input {...register("current_rate")} className="mt-1 w-full rounded border px-2 py-1 text-sm" placeholder="8.5" />
              {errors.current_rate && <p className="text-xs text-red-600">{errors.current_rate.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Rate Type</label>
              <select {...register("rate_type")} className="mt-1 w-full rounded border px-2 py-1 text-sm">
                <option value="">Select</option>
                <option value="fixed">Fixed</option>
                <option value="floating">Floating</option>
              </select>
              {errors.rate_type && <p className="text-xs text-red-600">{errors.rate_type.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Tenure (months)</label>
              <input type="number" {...register("tenure_months", { valueAsNumber: true })} className="mt-1 w-full rounded border px-2 py-1 text-sm" placeholder="240" />
              {errors.tenure_months && <p className="text-xs text-red-600">{errors.tenure_months.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Start Date</label>
              <input type="date" {...register("start_date")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              {errors.start_date && <p className="text-xs text-red-600">{errors.start_date.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Reference No. (optional)</label>
              <input {...register("reference_number")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
            </div>
          </div>
          {previewEmi && (
            <p className="mt-3 text-sm text-neutral-600">
              Estimated EMI: <span className="font-semibold">₹{Number(previewEmi).toLocaleString("en-IN", { minimumFractionDigits: 2 })}</span>
            </p>
          )}
          <button type="submit" disabled={create.isPending} className="mt-4 rounded bg-primary px-4 py-2 text-sm text-white disabled:opacity-50">
            {create.isPending ? "Saving..." : "Save Loan"}
          </button>
        </form>
      )}

      {loans?.length === 0 ? (
        <EmptyState message="No loans yet. Add your first loan above." />
      ) : (
        <DataTable columns={columns} rows={loans || []} />
      )}
    </div>
  );
}
