"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import ConfirmDialog from "@/components/common/ConfirmDialog";
import DataTable from "@/components/common/DataTable";
import EmptyState from "@/components/common/EmptyState";
import Money from "@/components/common/Money";
import ExportButton from "@/components/common/ExportButton";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import { INCOME_TYPES, incomeSchema } from "@/features/income/schemas";
import { useCreateIncome, useIncome, useReceiveIncome, useReverseIncome } from "@/features/income/hooks";
import { useAccounts } from "@/features/accounts/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function IncomePage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: income, isLoading, isError } = useIncome(workspaceId);
  const { data: accounts } = useAccounts(workspaceId);
  const create = useCreateIncome(workspaceId);
  const receive = useReceiveIncome(workspaceId);
  const reverse = useReverseIncome(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const [reverseId, setReverseId] = useState(null);
  const { register, handleSubmit, reset, formState: { errors } } =
    useForm({ resolver: zodResolver(incomeSchema), defaultValues: { income_type: "salary" } });

  const firstAccount = accounts?.[0]?.id;
  const today = new Date().toISOString().slice(0, 10);

  const onSubmit = async (data) => {
    await create.mutateAsync({ ...data, amount: data.amount });
    reset({ income_type: "salary" });
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load income.</div>;

  const columns = [
    { key: "name", header: "Source" },
    { key: "income_type", header: "Type" },
    { key: "amount", header: "Amount", render: (r) => <Money value={r.amount} /> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions",
      header: "",
      render: (row) => {
        if (row.status === "expected") {
          return (
            <button
              onClick={() => firstAccount && receive.mutate({ id: row.id, body: { account_id: firstAccount, received_date: today } })}
              className="text-sm text-positive hover:underline"
            >
              Receive
            </button>
          );
        }
        if (row.status === "received") {
          return (
            <button onClick={() => setReverseId(row.id)} className="text-sm text-neutral-500 hover:text-negative">
              Reverse
            </button>
          );
        }
        return null;
      },
    },
  ];

  return (
    <div>
      <PageHeader
        title="Income"
        action={
          <div className="flex gap-2">
            <ExportButton url={`/api/v1/workspaces/${workspaceId}/export/income`} filename="income.csv" />
            <button onClick={() => setShowForm((s) => !s)} className="rounded bg-neutral-900 px-4 py-2 text-sm text-white">
              {showForm ? "Close" : "Add income"}
            </button>
          </div>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 flex flex-wrap items-start gap-3">
          <div className="flex flex-col">
            <input {...register("name")} placeholder="Source (e.g. Salary)" className="rounded border p-2" />
            {errors.name && <span className="text-sm text-negative">{errors.name.message}</span>}
          </div>
          <select {...register("income_type")} className="rounded border p-2">
            {INCOME_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <input {...register("amount")} placeholder="Amount" className="rounded border p-2" />
          {errors.amount && <span className="text-sm text-negative">{errors.amount.message}</span>}
          <button disabled={create.isPending} className="rounded bg-neutral-900 p-2 text-sm text-white">Save</button>
        </form>
      )}

      {income.length === 0 ? (
        <EmptyState title="No income yet" description="Add your salary or other income."
          actionLabel="Add income" onAction={() => setShowForm(true)} />
      ) : (
        <DataTable columns={columns} rows={income} />
      )}

      <ConfirmDialog
        open={!!reverseId}
        title="Reverse this income?"
        message="This restores the account balance and marks the receipt reversed."
        onCancel={() => setReverseId(null)}
        onConfirm={() => { reverse.mutate(reverseId); setReverseId(null); }}
      />
    </div>
  );
}
