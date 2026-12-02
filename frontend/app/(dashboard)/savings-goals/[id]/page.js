"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import DataTable from "@/components/common/DataTable";
import ConfirmDialog from "@/components/common/ConfirmDialog";
import GoalProgressBar from "@/features/savings-goals/components/GoalProgressBar";
import { contributionSchema } from "@/features/savings-goals/schemas";
import {
  useCompleteGoal, useContributions, useGoal,
  useRecordContribution, useReverseContribution,
} from "@/features/savings-goals/hooks";
import { useAccounts } from "@/features/accounts/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function GoalDetailPage() {
  const { id } = useParams();
  const { workspaceId } = useEnsureWorkspace();
  const { data: goal } = useGoal(workspaceId, id);
  const { data: contribs } = useContributions(workspaceId, id);
  const { data: accounts } = useAccounts(workspaceId);
  const record = useRecordContribution(workspaceId, id);
  const reverse = useReverseContribution(workspaceId, id);
  const complete = useCompleteGoal(workspaceId, id);
  const [showForm, setShowForm] = useState(false);
  const [reverseId, setReverseId] = useState(null);
  const [showComplete, setShowComplete] = useState(false);

  const { register, handleSubmit, reset, formState: { errors } } =
    useForm({ resolver: zodResolver(contributionSchema) });

  const onSubmit = async (data) => {
    await record.mutateAsync(data);
    reset();
    setShowForm(false);
  };

  if (!goal) return <div className="text-neutral-500">Loading...</div>;

  const cols = [
    { key: "contribution_date", header: "Date" },
    { key: "amount", header: "Amount", render: (r) => <Money value={r.amount} /> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    { key: "notes", header: "Notes", render: (r) => r.notes || "—" },
    {
      key: "actions", header: "",
      render: (r) => r.status === "recorded"
        ? <button onClick={() => setReverseId(r.id)} className="text-xs text-neutral-500 hover:text-negative">Reverse</button>
        : null,
    },
  ];

  return (
    <div>
      <PageHeader
        title={goal.goal_name}
        action={
          goal.status === "active" ? (
            <button onClick={() => setShowComplete(true)} className="rounded bg-green-600 px-3 py-1.5 text-sm text-white">
              Mark Complete
            </button>
          ) : null
        }
      />

      <div className="mb-6 rounded border bg-white p-4">
        <div className="mb-4 grid grid-cols-2 gap-4 md:grid-cols-4">
          <div>
            <div className="text-xs text-neutral-500">Target</div>
            <div className="font-semibold"><Money value={goal.target_amount} /></div>
          </div>
          <div>
            <div className="text-xs text-neutral-500">Target Date</div>
            <div className="font-semibold">{goal.target_date}</div>
          </div>
          <div>
            <div className="text-xs text-neutral-500">Remaining</div>
            <div className="font-semibold"><Money value={goal.remaining || 0} /></div>
          </div>
          <div>
            <div className="text-xs text-neutral-500">Status</div>
            <StatusBadge status={goal.status} />
          </div>
        </div>
        <GoalProgressBar goal={goal} />
      </div>

      <div className="mb-4 flex items-center justify-between">
        <h3 className="font-semibold">Contributions</h3>
        {goal.status === "active" && (
          <button onClick={() => setShowForm((v) => !v)} className="rounded bg-neutral-900 px-3 py-1.5 text-sm text-white">
            {showForm ? "Cancel" : "Add Contribution"}
          </button>
        )}
      </div>

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-4 flex flex-wrap items-start gap-3 rounded border bg-white p-4">
          <div>
            <label className="block text-sm font-medium">Date</label>
            <input type="date" {...register("contribution_date")} className="mt-1 rounded border px-2 py-1 text-sm" />
            {errors.contribution_date && <p className="text-xs text-red-600">{errors.contribution_date.message}</p>}
          </div>
          <div>
            <label className="block text-sm font-medium">Amount (₹)</label>
            <input {...register("amount")} className="mt-1 rounded border px-2 py-1 text-sm" />
            {errors.amount && <p className="text-xs text-red-600">{errors.amount.message}</p>}
          </div>
          <div>
            <label className="block text-sm font-medium">Account</label>
            <select {...register("account_id")} className="mt-1 rounded border px-2 py-1 text-sm">
              <option value="">Select account</option>
              {(accounts || []).map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
            </select>
            {errors.account_id && <p className="text-xs text-red-600">{errors.account_id.message}</p>}
          </div>
          <button type="submit" disabled={record.isPending} className="mt-6 rounded bg-neutral-900 px-4 py-2 text-sm text-white disabled:opacity-50">Save</button>
        </form>
      )}

      {contribs?.length === 0 ? (
        <p className="text-neutral-400 text-sm">No contributions yet.</p>
      ) : (
        <DataTable columns={cols} rows={contribs || []} />
      )}

      <ConfirmDialog
        open={!!reverseId}
        title="Reverse this contribution?"
        message="This will restore the account balance."
        onCancel={() => setReverseId(null)}
        onConfirm={() => { reverse.mutate(reverseId); setReverseId(null); }}
      />
      <ConfirmDialog
        open={showComplete}
        title="Mark goal as complete?"
        message="This marks the goal complete. No further contributions can be recorded."
        onCancel={() => setShowComplete(false)}
        onConfirm={() => { complete.mutate(); setShowComplete(false); }}
      />
    </div>
  );
}
