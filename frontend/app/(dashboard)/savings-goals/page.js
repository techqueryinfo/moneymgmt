"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import EmptyState from "@/components/common/EmptyState";
import GoalProgressBar from "@/features/savings-goals/components/GoalProgressBar";
import { goalSchema } from "@/features/savings-goals/schemas";
import { useCreateGoal, useGoals } from "@/features/savings-goals/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function SavingsGoalsPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: goals, isLoading, isError } = useGoals(workspaceId);
  const create = useCreateGoal(workspaceId);
  const [showForm, setShowForm] = useState(false);

  const { register, handleSubmit, reset, formState: { errors } } =
    useForm({ resolver: zodResolver(goalSchema) });

  const onSubmit = async (data) => {
    await create.mutateAsync(data);
    reset();
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load savings goals.</div>;

  return (
    <div>
      <PageHeader
        title="Savings Goals"
        action={
          <button onClick={() => setShowForm((v) => !v)} className="rounded bg-primary px-3 py-1.5 text-sm text-white">
            {showForm ? "Cancel" : "Add Goal"}
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 rounded border bg-white p-4 shadow-sm">
          <div className="grid grid-cols-2 gap-4 md:grid-cols-3">
            <div>
              <label className="block text-sm font-medium">Goal Name</label>
              <input {...register("goal_name")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              {errors.goal_name && <p className="text-xs text-red-600">{errors.goal_name.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Target Amount (₹)</label>
              <input {...register("target_amount")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              {errors.target_amount && <p className="text-xs text-red-600">{errors.target_amount.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Target Date</label>
              <input type="date" {...register("target_date")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              {errors.target_date && <p className="text-xs text-red-600">{errors.target_date.message}</p>}
            </div>
            <div className="col-span-2">
              <label className="block text-sm font-medium">Description</label>
              <input {...register("description")} className="mt-1 w-full rounded border px-2 py-1 text-sm" placeholder="optional" />
            </div>
          </div>
          <button type="submit" disabled={create.isPending} className="mt-4 rounded bg-primary px-4 py-2 text-sm text-white disabled:opacity-50">
            {create.isPending ? "Saving..." : "Save Goal"}
          </button>
        </form>
      )}

      {goals?.length === 0 ? (
        <EmptyState message="No savings goals yet." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {(goals || []).map((g) => (
            <Link key={g.id} href={`/savings-goals/${g.id}`}
              className="block rounded border bg-white p-4 shadow-sm hover:shadow-md transition-shadow">
              <div className="mb-3 flex items-start justify-between">
                <div>
                  <div className="font-semibold text-neutral-800">{g.goal_name}</div>
                  {g.description && <div className="text-xs text-neutral-500">{g.description}</div>}
                </div>
                <StatusBadge status={g.status} />
              </div>
              <GoalProgressBar goal={g} />
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
