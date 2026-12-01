"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import DataTable from "@/components/common/DataTable";
import EmptyState from "@/components/common/EmptyState";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import {
  ACCOUNT_TYPES,
  accountSchema,
  balanceSchema,
} from "@/features/accounts/schemas";
import {
  useAccounts,
  useCreateAccount,
  useUpdateBalance,
} from "@/features/accounts/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function AccountsPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: accounts, isLoading, isError } = useAccounts(workspaceId);
  const create = useCreateAccount(workspaceId);
  const updateBal = useUpdateBalance(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const [balanceFor, setBalanceFor] = useState(null);

  const accForm = useForm({
    resolver: zodResolver(accountSchema),
    defaultValues: { account_type: "savings" },
  });
  const balForm = useForm({ resolver: zodResolver(balanceSchema) });

  const onCreate = async (data) => {
    await create.mutateAsync({
      name: data.name,
      account_type: data.account_type,
      opening_balance: data.opening_balance || "0.00",
    });
    accForm.reset({ account_type: "savings" });
    setShowForm(false);
  };

  const onBalance = async (data) => {
    await updateBal.mutateAsync({ id: balanceFor, body: data });
    balForm.reset();
    setBalanceFor(null);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load accounts.</div>;

  const columns = [
    { key: "name", header: "Account" },
    { key: "account_type", header: "Type" },
    { key: "current_balance", header: "Balance", render: (r) => <Money value={r.current_balance} /> },
    {
      key: "actions",
      header: "",
      render: (row) => (
        <button
          onClick={() => setBalanceFor(row.id)}
          className="text-sm text-neutral-500 hover:text-neutral-900"
        >
          Update balance
        </button>
      ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="Accounts"
        action={
          <button
            onClick={() => setShowForm((s) => !s)}
            className="rounded bg-neutral-900 px-4 py-2 text-sm text-white"
          >
            {showForm ? "Close" : "Add account"}
          </button>
        }
      />

      {showForm && (
        <form onSubmit={accForm.handleSubmit(onCreate)} className="mb-6 flex flex-wrap items-start gap-3">
          <div className="flex flex-col">
            <input {...accForm.register("name")} placeholder="Account name" className="rounded border p-2" />
            {accForm.formState.errors.name && (
              <span className="text-sm text-negative">{accForm.formState.errors.name.message}</span>
            )}
          </div>
          <select {...accForm.register("account_type")} className="rounded border p-2">
            {ACCOUNT_TYPES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
          <input
            {...accForm.register("opening_balance")}
            placeholder="Opening balance"
            className="rounded border p-2"
          />
          <button disabled={create.isPending} className="rounded bg-neutral-900 p-2 text-sm text-white">
            Save
          </button>
        </form>
      )}

      {accounts.length === 0 ? (
        <EmptyState
          title="No accounts yet"
          description="Add a bank account, wallet or card to start tracking balances."
          actionLabel="Add account"
          onAction={() => setShowForm(true)}
        />
      ) : (
        <DataTable columns={columns} rows={accounts} />
      )}

      {balanceFor && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
          <form
            onSubmit={balForm.handleSubmit(onBalance)}
            className="w-full max-w-sm rounded bg-white p-6 shadow-lg"
          >
            <p className="mb-4 font-medium">Update balance</p>
            <input {...balForm.register("balance")} placeholder="New balance" className="mb-1 w-full rounded border p-2" />
            {balForm.formState.errors.balance && (
              <span className="text-sm text-negative">{balForm.formState.errors.balance.message}</span>
            )}
            <input
              type="date"
              {...balForm.register("effective_date")}
              className="mb-1 mt-3 w-full rounded border p-2"
            />
            {balForm.formState.errors.effective_date && (
              <span className="text-sm text-negative">
                {balForm.formState.errors.effective_date.message}
              </span>
            )}
            <input {...balForm.register("note")} placeholder="Note (optional)" className="mt-3 w-full rounded border p-2" />
            <div className="mt-5 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => setBalanceFor(null)}
                className="rounded border px-4 py-2 text-sm"
              >
                Cancel
              </button>
              <button disabled={updateBal.isPending} className="rounded bg-neutral-900 px-4 py-2 text-sm text-white">
                Save
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
