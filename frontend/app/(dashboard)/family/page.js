"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import Link from "next/link";
import DataTable from "@/components/common/DataTable";
import EmptyState from "@/components/common/EmptyState";
import PageHeader from "@/components/common/PageHeader";
import {
  RELATIONS,
  familyMemberSchema,
} from "@/features/family/schemas";
import {
  useArchiveMember,
  useCreateMember,
  useFamilyMembers,
} from "@/features/family/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function FamilyPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: members, isLoading, isError } = useFamilyMembers(workspaceId);
  const create = useCreateMember(workspaceId);
  const archive = useArchiveMember(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({ resolver: zodResolver(familyMemberSchema), defaultValues: { relation: "other" } });

  const onSubmit = async (data) => {
    await create.mutateAsync(data);
    reset();
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load family members.</div>;

  const columns = [
    {
      key: "name",
      header: "Name",
      render: (row) => (
        <Link href={`/family/${row.id}`} className="font-medium text-neutral-900 hover:underline">
          {row.name}
        </Link>
      ),
    },
    { key: "relation", header: "Relation" },
    {
      key: "actions",
      header: "",
      render: (row) =>
        row.relation !== "self" ? (
          <button
            onClick={() => archive.mutate(row.id)}
            className="text-sm text-neutral-500 hover:text-negative"
          >
            Archive
          </button>
        ) : (
          <span className="text-xs text-neutral-400">You</span>
        ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="Family Members"
        action={
          <button
            onClick={() => setShowForm((s) => !s)}
            className="rounded bg-neutral-900 px-4 py-2 text-sm text-white"
          >
            {showForm ? "Close" : "Add member"}
          </button>
        }
      />

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 flex items-start gap-3">
          <div className="flex flex-col">
            <input {...register("name")} placeholder="Full name" className="rounded border p-2" />
            {errors.name && <span className="text-sm text-negative">{errors.name.message}</span>}
          </div>
          <select {...register("relation")} className="rounded border p-2">
            {RELATIONS.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
          <button disabled={create.isPending} className="rounded bg-neutral-900 p-2 text-sm text-white">
            Save
          </button>
        </form>
      )}

      {members.length === 0 ? (
        <EmptyState
          title="No family members yet"
          description="Add the people whose finances you track."
          actionLabel="Add member"
          onAction={() => setShowForm(true)}
        />
      ) : (
        <DataTable columns={columns} rows={members} />
      )}
    </div>
  );
}
