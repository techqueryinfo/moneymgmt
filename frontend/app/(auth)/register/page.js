"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { registerSchema } from "@/features/auth/schemas";
import { useRegister } from "@/hooks/use-auth";

export default function RegisterPage() {
  const router = useRouter();
  const signup = useRegister();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (data) => {
    await signup.mutateAsync(data);
    router.push("/login");
  };

  return (
    <main className="mx-auto flex min-h-screen max-w-sm flex-col justify-center gap-4 p-6">
      <h1 className="text-2xl font-semibold">Create account</h1>
      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-3">
        <input {...register("full_name")} placeholder="Full name" className="rounded border p-2" />
        {errors.full_name && (
          <span className="text-sm text-negative">{errors.full_name.message}</span>
        )}
        <input {...register("email")} placeholder="Email" className="rounded border p-2" />
        {errors.email && <span className="text-sm text-negative">{errors.email.message}</span>}
        <input
          {...register("password")}
          type="password"
          placeholder="Password"
          className="rounded border p-2"
        />
        {errors.password && (
          <span className="text-sm text-negative">{errors.password.message}</span>
        )}
        {signup.isError && <span className="text-sm text-negative">{signup.error.message}</span>}
        <button disabled={signup.isPending} className="rounded bg-neutral-900 p-2 text-white">
          {signup.isPending ? "Creating..." : "Create account"}
        </button>
      </form>
      <a href="/login" className="text-sm text-neutral-600">
        Back to sign in
      </a>
    </main>
  );
}
