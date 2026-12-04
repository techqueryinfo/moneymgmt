"use client";

import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useMe, useUpdateProfile } from "@/hooks/use-auth";

const schema = z.object({
  full_name: z.string().min(1, "Name is required").max(255),
  timezone: z.string().min(1).max(64),
  currency: z.string().min(1).max(8),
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

export default function ProfilePage() {
  const { data: me, isLoading } = useMe();
  const update = useUpdateProfile();

  const { register, handleSubmit, reset, formState: { errors, isDirty } } = useForm({
    resolver: zodResolver(schema),
  });

  useEffect(() => {
    if (me) reset({ full_name: me.full_name, timezone: me.timezone, currency: me.currency });
  }, [me, reset]);

  const onSubmit = async (data) => {
    await update.mutateAsync(data);
    reset(data);
  };

  if (isLoading) return <div className="text-neutral-500">Loading...</div>;

  return (
    <div className="max-w-md">
      <h2 className="mb-4 text-base font-semibold">Profile</h2>
      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
        <div>
          <label className="mb-1 block text-sm font-medium text-neutral-700">Display name</label>
          <input {...register("full_name")} className="w-full rounded border p-2 text-sm" />
          {errors.full_name && <p className="mt-1 text-xs text-red-500">{errors.full_name.message}</p>}
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-neutral-700">Timezone</label>
          <select {...register("timezone")} className="w-full rounded border p-2 text-sm">
            {TIMEZONES.map((tz) => <option key={tz} value={tz}>{tz}</option>)}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-neutral-700">Currency</label>
          <select {...register("currency")} className="w-full rounded border p-2 text-sm">
            {CURRENCIES.map((c) => <option key={c} value={c}>{c}</option>)}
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
    </div>
  );
}
