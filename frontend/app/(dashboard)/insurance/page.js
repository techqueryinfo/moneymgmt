"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import ExportButton from "@/components/common/ExportButton";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import EmptyState from "@/components/common/EmptyState";
import { policySchema } from "@/features/insurance/schemas";
import { usePolicies, useCreatePolicy, useCoverageSummary } from "@/features/insurance/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";
import { useFamilyMembers } from "@/features/family/hooks";

const POLICY_TYPES = [
  "lic", "life", "term", "health", "vehicle", "home", "accident", "ulip", "endowment", "other"
];
const FREQUENCIES = ["monthly", "quarterly", "half_yearly", "yearly"];

export default function InsurancePage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: policies, isLoading, isError } = usePolicies(workspaceId);
  const { data: summary } = useCoverageSummary(workspaceId);
  const { data: members } = useFamilyMembers(workspaceId);
  const create = useCreatePolicy(workspaceId);
  const [showForm, setShowForm] = useState(false);
  const [selectedMembers, setSelectedMembers] = useState([]);

  const { register, handleSubmit, reset, formState: { errors } } =
    useForm({ resolver: zodResolver(policySchema) });

  const toggleMember = (id) =>
    setSelectedMembers((prev) =>
      prev.includes(id) ? prev.filter((m) => m !== id) : [...prev, id]
    );

  const onSubmit = async (data) => {
    await create.mutateAsync({ ...data, insured_member_ids: selectedMembers });
    reset();
    setSelectedMembers([]);
    setShowForm(false);
  };

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load insurance policies.</div>;

  return (
    <div>
      <PageHeader
        title="Insurance & LIC"
        action={
          <div className="flex gap-2">
            <ExportButton url={`/api/v1/workspaces/${workspaceId}/export/insurance`} filename="insurance.csv" />
            <button onClick={() => setShowForm((v) => !v)} className="rounded bg-primary px-3 py-1.5 text-sm text-white">
              {showForm ? "Cancel" : "Add Policy"}
            </button>
          </div>
        }
      />

      {summary && (
        <div className="mb-6 grid grid-cols-2 gap-4 rounded border bg-white p-4 md:grid-cols-4">
          <div>
            <div className="text-xs text-neutral-500">Active Policies</div>
            <div className="text-2xl font-semibold">{summary.active_count}</div>
          </div>
          <div>
            <div className="text-xs text-neutral-500">Annual Premium</div>
            <div className="text-lg font-semibold"><Money value={summary.total_annual_premium} /></div>
          </div>
          {(summary.by_type || []).slice(0, 2).map((t) => (
            <div key={t.policy_type}>
              <div className="text-xs capitalize text-neutral-500">{t.policy_type} cover</div>
              <div className="text-lg font-semibold"><Money value={t.total_sum_assured} /></div>
            </div>
          ))}
        </div>
      )}

      {showForm && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 rounded border bg-white p-4 shadow-sm">
          <div className="grid grid-cols-2 gap-4 md:grid-cols-3">
            <div>
              <label className="block text-sm font-medium">Provider</label>
              <input {...register("provider")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              {errors.provider && <p className="text-xs text-red-600">{errors.provider.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Policy Name</label>
              <input {...register("policy_name")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              {errors.policy_name && <p className="text-xs text-red-600">{errors.policy_name.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Type</label>
              <select {...register("policy_type")} className="mt-1 w-full rounded border px-2 py-1 text-sm">
                <option value="">Select</option>
                {POLICY_TYPES.map((t) => <option key={t} value={t}>{t.toUpperCase()}</option>)}
              </select>
              {errors.policy_type && <p className="text-xs text-red-600">{errors.policy_type.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Premium (₹)</label>
              <input {...register("premium_amount")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              {errors.premium_amount && <p className="text-xs text-red-600">{errors.premium_amount.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Frequency</label>
              <select {...register("premium_frequency")} className="mt-1 w-full rounded border px-2 py-1 text-sm">
                <option value="">Select</option>
                {FREQUENCIES.map((f) => <option key={f} value={f}>{f.replace("_", " ")}</option>)}
              </select>
              {errors.premium_frequency && <p className="text-xs text-red-600">{errors.premium_frequency.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Start Date</label>
              <input type="date" {...register("start_date")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              {errors.start_date && <p className="text-xs text-red-600">{errors.start_date.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Sum Assured (₹)</label>
              <input {...register("sum_assured")} className="mt-1 w-full rounded border px-2 py-1 text-sm" placeholder="optional" />
            </div>
            <div>
              <label className="block text-sm font-medium">Reference No.</label>
              <input {...register("reference_number")} className="mt-1 w-full rounded border px-2 py-1 text-sm" placeholder="optional" />
            </div>
          </div>
          {members && members.length > 0 && (
            <div className="mt-4">
              <label className="block text-sm font-medium mb-2">Insured Members</label>
              <div className="flex flex-wrap gap-2">
                {members.map((m) => (
                  <label key={m.id} className="flex items-center gap-1 text-sm cursor-pointer">
                    <input
                      type="checkbox"
                      checked={selectedMembers.includes(m.id)}
                      onChange={() => toggleMember(m.id)}
                    />
                    {m.name}
                  </label>
                ))}
              </div>
            </div>
          )}
          <button type="submit" disabled={create.isPending} className="mt-4 rounded bg-primary px-4 py-2 text-sm text-white disabled:opacity-50">
            {create.isPending ? "Saving..." : "Save Policy"}
          </button>
        </form>
      )}

      {policies?.length === 0 ? (
        <EmptyState message="No insurance policies yet." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {(policies || []).map((p) => (
            <Link key={p.id} href={`/insurance/${p.id}`}
              className="block rounded border bg-white p-4 shadow-sm hover:shadow-md transition-shadow">
              <div className="flex items-start justify-between">
                <div>
                  <div className="font-semibold text-neutral-800">{p.policy_name}</div>
                  <div className="text-sm text-neutral-500">{p.provider}</div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="rounded bg-neutral-100 px-2 py-0.5 text-xs uppercase text-neutral-600">{p.policy_type}</span>
                  <StatusBadge status={p.status} />
                </div>
              </div>
              <div className="mt-3 grid grid-cols-2 gap-2 text-sm">
                <div>
                  <span className="text-neutral-500">Premium: </span>
                  <span className="font-medium"><Money value={p.premium_amount} /></span>
                  <span className="text-neutral-500"> / {p.premium_frequency.replace("_", " ")}</span>
                </div>
                {p.sum_assured && (
                  <div>
                    <span className="text-neutral-500">Sum assured: </span>
                    <span className="font-medium"><Money value={p.sum_assured} /></span>
                  </div>
                )}
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
