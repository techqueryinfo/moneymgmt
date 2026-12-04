"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import ConfirmDialog from "@/components/common/ConfirmDialog";
import DataTable from "@/components/common/DataTable";
import EmptyState from "@/components/common/EmptyState";
import ExportButton from "@/components/common/ExportButton";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import AllocationFields, { allocationsBalanced } from "@/features/expenses/components/AllocationFields";
import { expenseSchema } from "@/features/expenses/schemas";
import { useCreateExpense, useExpenses, usePayExpense, useReverseExpense } from "@/features/expenses/hooks";
import { useAccounts } from "@/features/accounts/hooks";
import { useCategories } from "@/features/categories/hooks";
import { useFamilyMembers } from "@/features/family/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function ExpensesPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: expenses, isLoading, isError } = useExpenses(workspaceId);
  const { data: accounts } = useAccounts(workspaceId);
  const { data: categories } = useCategories(workspaceId);
  const { data: members } = useFamilyMembers(workspaceId);
  const create = useCreateExpense(workspaceId);
  const pay = usePayExpense(workspaceId);
  const reverse = useReverseExpense(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const [allocations, setAllocations] = useState([]);
  const [reverseId, setReverseId] = useState(null);
  const [allocError, setAllocError] = useState("");
  const { register, handleSubmit, reset, watch, formState: { errors } } =
    useForm({ resolver: zodResolver(expenseSchema) });

  const firstAccount = accounts?.[0]?.id;
  const amount = watch("amount");

  const onSubmit = async (data) => {
    if (!allocationsBalanced(allocations, data.amount)) {
      setAllocError("Allocations must sum to the amount");
      return;
    }
    setAllocError("");
    await create.mutateAsync({
      category_id: data.category_id,
      amount: data.amount,
      expense_date: data.expense_date,
      merchant: data.merchant || null,
      allocations: allocations.map((a) => ({ member_id: a.member_id, amount: a.amount })),
    });
    reset();
    setAllocations([]);
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load expenses.</div>;

  const columns = [
    { key: "expense_date", header: "Date" },
    { key: "merchant", header: "Merchant", render: (r) => r.merchant || "—" },
    { key: "amount", header: "Amount", render: (r) => <Money value={r.amount} /> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions",
      header: "",
      render: (row) => {
        if (row.status === "planned") {
          return (
            <button
              onClick={() => firstAccount && pay.mutate({ id: row.id, body: { account_id: firstAccount } })}
              className="text-sm text-positive hover:underline"
            >
              Pay
            </button>
          );
        }
        if (row.status === "paid") {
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
        title="Expenses"
        action={
          <div className="flex gap-2">
            <ExportButton url={`/api/v1/workspaces/${workspaceId}/export/expenses`} filename="expenses.csv" />
            <button onClick={() => setShowForm((s) => !s)} className="rounded bg-neutral-900 px-4 py-2 text-sm text-white">
              {showForm ? "Close" : "Add expense"}
            </button>
          </div>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 flex flex-col gap-3">
          <div className="flex flex-wrap items-start gap-3">
            <select {...register("category_id")} className="rounded border p-2">
              <option value="">Category…</option>
              {(categories || []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            <input {...register("amount")} placeholder="Amount" className="rounded border p-2" />
            <input type="date" {...register("expense_date")} className="rounded border p-2" />
            <input {...register("merchant")} placeholder="Merchant (optional)" className="rounded border p-2" />
            <button disabled={create.isPending} className="rounded bg-neutral-900 p-2 text-sm text-white">Save</button>
          </div>
          {errors.category_id && <span className="text-sm text-negative">{errors.category_id.message}</span>}
          {errors.amount && <span className="text-sm text-negative">{errors.amount.message}</span>}
          {errors.expense_date && <span className="text-sm text-negative">{errors.expense_date.message}</span>}
          <AllocationFields members={members} value={allocations} onChange={setAllocations} expenseAmount={amount} />
          {allocError && <span className="text-sm text-negative">{allocError}</span>}
        </form>
      )}

      {expenses.length === 0 ? (
        <EmptyState title="No expenses yet" description="Record your first expense."
          actionLabel="Add expense" onAction={() => setShowForm(true)} />
      ) : (
        <DataTable columns={columns} rows={expenses} />
      )}

      <ConfirmDialog
        open={!!reverseId}
        title="Reverse this expense?"
        message="This restores the account balance and marks the expense reversed."
        onCancel={() => setReverseId(null)}
        onConfirm={() => { reverse.mutate(reverseId); setReverseId(null); }}
      />
    </div>
  );
}
