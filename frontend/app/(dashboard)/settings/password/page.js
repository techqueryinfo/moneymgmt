"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useChangePassword } from "@/hooks/use-auth";

const schema = z
  .object({
    current_password: z.string().min(1, "Required"),
    new_password: z.string().min(8, "Minimum 8 characters"),
    confirm_password: z.string().min(1, "Required"),
  })
  .refine((d) => d.new_password === d.confirm_password, {
    message: "Passwords do not match",
    path: ["confirm_password"],
  });

export default function PasswordPage() {
  const change = useChangePassword();
  const [serverError, setServerError] = useState(null);
  const [success, setSuccess] = useState(false);

  const { register, handleSubmit, reset, formState: { errors } } = useForm({
    resolver: zodResolver(schema),
  });

  const onSubmit = async (data) => {
    setServerError(null);
    setSuccess(false);
    try {
      await change.mutateAsync({
        current_password: data.current_password,
        new_password: data.new_password,
      });
      setSuccess(true);
      reset();
    } catch (err) {
      const code = err?.detail?.code || err?.code;
      if (code === "wrong_password") setServerError("Current password is incorrect.");
      else if (code === "same_password") setServerError("New password must differ from current password.");
      else setServerError("Failed to change password. Please try again.");
    }
  };

  return (
    <div className="max-w-md">
      <h2 className="mb-4 text-base font-semibold">Change Password</h2>
      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
        <div>
          <label className="mb-1 block text-sm font-medium text-neutral-700">Current password</label>
          <input type="password" {...register("current_password")} className="w-full rounded border p-2 text-sm" />
          {errors.current_password && <p className="mt-1 text-xs text-red-500">{errors.current_password.message}</p>}
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-neutral-700">New password</label>
          <input type="password" {...register("new_password")} className="w-full rounded border p-2 text-sm" />
          {errors.new_password && <p className="mt-1 text-xs text-red-500">{errors.new_password.message}</p>}
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-neutral-700">Confirm new password</label>
          <input type="password" {...register("confirm_password")} className="w-full rounded border p-2 text-sm" />
          {errors.confirm_password && <p className="mt-1 text-xs text-red-500">{errors.confirm_password.message}</p>}
        </div>
        {serverError && <p className="text-sm text-red-500">{serverError}</p>}
        {success && <p className="text-sm text-green-600">Password changed successfully.</p>}
        <div>
          <button
            type="submit"
            disabled={change.isPending}
            className="rounded bg-neutral-900 px-4 py-2 text-sm text-white disabled:opacity-50"
          >
            {change.isPending ? "Saving…" : "Change password"}
          </button>
        </div>
      </form>
    </div>
  );
}
