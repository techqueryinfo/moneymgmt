"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import DataTable from "@/components/common/DataTable";
import EmptyState from "@/components/common/EmptyState";
import PageHeader from "@/components/common/PageHeader";
import { categorySchema } from "@/features/categories/schemas";
import {
  useArchiveCategory,
  useCategories,
  useCreateCategory,
} from "@/features/categories/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function CategoriesPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: cats, isLoading, isError } = useCategories(workspaceId);
  const create = useCreateCategory(workspaceId);
  const archive = useArchiveCategory(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({ resolver: zodResolver(categorySchema) });

  const onSubmit = async (data) => {
    await create.mutateAsync({ name: data.name });
    reset();
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load categories.</div>;

  const columns = [
    { key: "name", header: "Category" },
    {
      key: "actions",
      header: "",
      render: (row) =>
        row.status === "active" ? (
          <button
            onClick={() => archive.mutate(row.id)}
            className="text-sm text-neutral-500 hover:text-negative"
          >
            Archive
          </button>
        ) : null,
    },
  ];

  return (
    <div>
      <PageHeader
        title="Expense Categories"
        action={
          <button
            onClick={() => setShowForm((s) => !s)}
            className="rounded bg-neutral-900 px-4 py-2 text-sm text-white"
          >
            {showForm ? "Close" : "Add category"}
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 flex items-start gap-3">
          <div className="flex flex-col">
            <input {...register("name")} placeholder="Category name" className="rounded border p-2" />
            {errors.name && <span className="text-sm text-negative">{errors.name.message}</span>}
          </div>
          <button disabled={create.isPending} className="rounded bg-neutral-900 p-2 text-sm text-white">
            Save
          </button>
        </form>
      )}

      {cats.length === 0 ? (
        <EmptyState
          title="No categories yet"
          description="Add your first expense category."
          actionLabel="Add category"
          onAction={() => setShowForm(true)}
        />
      ) : (
        <DataTable columns={columns} rows={cats} />
      )}
    </div>
  );
}
