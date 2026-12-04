"use client";

import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useUpdateWorkspace } from "@/hooks/use-auth";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api-client";

const schema = z.object({
  name: z.string().min(1, "Name is required").max(255),
  currency: z.string().min(1).max(8),
  timezone: z.string().min(1).max(64),
});

const TIMEZONES = [
  "Asia/Kolkata",
  "Asia/Dubai",
  "Asia/Singapore",
  "Europe/London",
  "America/New_York",
  "America/Los_Angeles",
  "UTC",
];

const CURRENCIES = ["INR", "USD", "EUR", "GBP", "AED", "SGD"];

export default function WorkspacePage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const { data: ws } = useQuery({
    queryKey: ["workspaces", workspaceId],
    queryFn: () => apiFetch(`/api/v1/workspaces/${workspaceId}`),
    enabled: !!workspaceId,
  });
  const update = useUpdateWorkspace(workspaceId);

  const { register, handleSubmit, reset, formState: { errors, isDirty } } = useForm({
    resolver: zodResolver(schema),
  });

  useEffect(() => {
    if (ws) reset({ name: ws.name, currency: ws.currency, timezone: ws.timezone });
  }, [ws, reset]);

  const onSubmit = async (data) => {
    await update.mutateAsync(data);
    reset(data);
  };

  if (wsLoading || !ws) return <div className="text-neutral-500">Loading...</div>;

  return (
    <div className="max-w-md">
      <h2 className="mb-4 text-base font-semibold">Workspace Settings</h2>
      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
        <div>
          <label className="mb-1 block text-sm font-medium text-neutral-700">Workspace name</label>
          <input {...register("name")} className="w-full rounded border p-2 text-sm" />
          {errors.name && <p className="mt-1 text-xs text-red-500">{errors.name.message}</p>}
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-neutral-700">Currency</label>
          <select {...register("currency")} className="w-full rounded border p-2 text-sm">
            {CURRENCIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-neutral-700">Timezone</label>
          <select {...register("timezone")} className="w-full rounded border p-2 text-sm">
            {TIMEZONES.map((tz) => <option key={tz} value={tz}>{tz}</option>)}
          </select>
        </div>
        <div className="flex items-center gap-3">
          <button
            type="submit"
            disabled={!isDirty || update.isPending}
            className="rounded bg-neutral-900 px-4 py-2 text-sm text-white disabled:opacity-50"
          >
            {update.isPending ? "Saving…" : "Save changes"}
          </button>
          {update.isSuccess && !isDirty && <span className="text-sm text-green-600">Saved.</span>}
        </div>
      </form>
      <div className="mt-6 rounded border bg-neutral-50 p-3 text-xs text-neutral-500">
        Workspace ID: {workspaceId}
      </div>
    </div>
  );
}
