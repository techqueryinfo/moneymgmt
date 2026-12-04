"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import ConfirmDialog from "@/components/common/ConfirmDialog";
import DataTable from "@/components/common/DataTable";
import EmptyState from "@/components/common/EmptyState";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import { transferSchema } from "@/features/transfers/schemas";
import { useCreateTransfer, useReverseTransfer, useTransfers } from "@/features/transfers/hooks";
import { useAccounts } from "@/features/accounts/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function TransfersPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: transfers, isLoading, isError } = useTransfers(workspaceId);
  const { data: accounts } = useAccounts(workspaceId);
  const create = useCreateTransfer(workspaceId);
  const reverse = useReverseTransfer(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const [reverseId, setReverseId] = useState(null);
  const { register, handleSubmit, reset, formState: { errors } } =
    useForm({ resolver: zodResolver(transferSchema) });

  const accById = Object.fromEntries((accounts || []).map((a) => [a.id, a.name]));

  const onSubmit = async (data) => {
    await create.mutateAsync(data);
    reset();
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load transfers.</div>;

  const columns = [
    { key: "transfer_date", header: "Date" },
    { key: "from_account_id", header: "From", render: (r) => accById[r.from_account_id] || "—" },
    { key: "to_account_id", header: "To", render: (r) => accById[r.to_account_id] || "—" },
    { key: "amount", header: "Amount", render: (r) => <Money value={r.amount} /> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions",
      header: "",
      render: (row) =>
        row.status === "completed" ? (
          <button onClick={() => setReverseId(row.id)} className="text-sm text-neutral-500 hover:text-negative">
            Reverse
          </button>
        ) : null,
    },
  ];

  return (
    <div>
      <PageHeader
        title="Transfers"
        action={
          <button onClick={() => setShowForm((s) => !s)} className="rounded bg-neutral-900 px-4 py-2 text-sm text-white">
            {showForm ? "Close" : "Add transfer"}
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 flex flex-wrap items-start gap-3">
          <select {...register("from_account_id")} className="rounded border p-2">
            <option value="">From account…</option>
            {(accounts || []).map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
          </select>
          <select {...register("to_account_id")} className="rounded border p-2">
            <option value="">To account…</option>
            {(accounts || []).map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
          </select>
          <input {...register("amount")} placeholder="Amount" className="rounded border p-2" />
          <input type="date" {...register("transfer_date")} className="rounded border p-2" />
          <button disabled={create.isPending} className="rounded bg-neutral-900 p-2 text-sm text-white">Save</button>
          {errors.to_account_id && <span className="w-full text-sm text-negative">{errors.to_account_id.message}</span>}
          {errors.amount && <span className="w-full text-sm text-negative">{errors.amount.message}</span>}
        </form>
      )}

      {transfers.length === 0 ? (
        <EmptyState title="No transfers yet" description="Move money between your accounts."
          actionLabel="Add transfer" onAction={() => setShowForm(true)} />
      ) : (
        <DataTable columns={columns} rows={transfers} />
      )}

      <ConfirmDialog
        open={!!reverseId}
        title="Reverse this transfer?"
        message="This moves the money back to the original account."
        onCancel={() => setReverseId(null)}
        onConfirm={() => { reverse.mutate(reverseId); setReverseId(null); }}
      />
    </div>
  );
}
