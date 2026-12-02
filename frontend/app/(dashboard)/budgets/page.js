"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import EmptyState from "@/components/common/EmptyState";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import BudgetCategoryFields from "@/features/budgets/components/BudgetCategoryFields";
import UtilizationBar from "@/features/budgets/components/UtilizationBar";
import { budgetSchema } from "@/features/budgets/schemas";
import { useBudgets, useCreateBudget } from "@/features/budgets/hooks";
import { useCategories } from "@/features/categories/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function BudgetsPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: budgets, isLoading, isError } = useBudgets(workspaceId);
  const { data: categories } = useCategories(workspaceId);
  const create = useCreateBudget(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const [lines, setLines] = useState([]);
  const catName = Object.fromEntries((categories || []).map((c) => [c.id, c.name]));
  const { register, handleSubmit, reset, formState: { errors } } =
    useForm({ resolver: zodResolver(budgetSchema), defaultValues: { period_type: "month" } });

  const onSubmit = async (data) => {
    await create.mutateAsync({
      name: data.name,
      period_type: data.period_type,
      period_start: data.period_start,
      overall_limit: data.overall_limit || null,
      categories: lines.filter((l) => l.category_id && l.limit_amount),
    });
    reset({ period_type: "month" });
    setLines([]);
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load budgets.</div>;

  return (
    <div>
      <PageHeader
        title="Budgets"
        action={
          <button onClick={() => setShowForm((s) => !s)} className="rounded bg-neutral-900 px-4 py-2 text-sm text-white">
            {showForm ? "Close" : "Add budget"}
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 flex flex-col gap-3">
          <div className="flex flex-wrap items-start gap-3">
            <input {...register("name")} placeholder="Name (e.g. December 2026)" className="rounded border p-2" />
            <select {...register("period_type")} className="rounded border p-2">
              <option value="month">month</option>
              <option value="quarter">quarter</option>
              <option value="year">year</option>
            </select>
            <input type="date" {...register("period_start")} className="rounded border p-2" />
            <input {...register("overall_limit")} placeholder="Overall limit (optional)" className="rounded border p-2" />
            <button disabled={create.isPending} className="rounded bg-neutral-900 p-2 text-sm text-white">Save</button>
          </div>
          {errors.name && <span className="text-sm text-negative">{errors.name.message}</span>}
          {errors.period_start && <span className="text-sm text-negative">{errors.period_start.message}</span>}
          <BudgetCategoryFields categories={categories} value={lines} onChange={setLines} />
        </form>
      )}

      {budgets.length === 0 ? (
        <EmptyState title="No budgets yet" description="Set monthly limits to track spending."
          actionLabel="Add budget" onAction={() => setShowForm(true)} />
      ) : (
        <div className="flex flex-col gap-6">
          {budgets.map((b) => (
            <div key={b.id} className="rounded border bg-white p-4">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="font-semibold">{b.name}</h2>
                <span className="text-sm text-neutral-500">{b.period_type}</span>
              </div>
              {b.overall_limit && (
                <div className="mb-4">
                  <div className="mb-1 flex justify-between text-sm">
                    <span>Overall</span>
                    <span><Money value={b.overall.actual} /> / <Money value={b.overall_limit} /></span>
                  </div>
                  <UtilizationBar line={b.overall} />
                </div>
              )}
              {b.categories.map((line) => (
                <div key={line.category_id} className="mb-3">
                  <div className="mb-1 flex justify-between text-sm">
                    <span>{catName[line.category_id] || "Category"}</span>
                    <span><Money value={line.actual} /> / <Money value={line.limit} /></span>
                  </div>
                  <UtilizationBar line={line} />
                </div>
              ))}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
