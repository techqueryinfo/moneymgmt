"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { loginSchema } from "@/features/auth/schemas";
import { useLogin } from "@/hooks/use-auth";

export default function LoginPage() {
  const router = useRouter();
  const login = useLogin();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (data) => {
    await login.mutateAsync(data);
    router.push("/dashboard");
  };

  return (
    <main className="mx-auto flex min-h-screen max-w-sm flex-col justify-center gap-4 p-6">
      <h1 className="text-2xl font-semibold">Sign in</h1>
      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-3">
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
        {login.isError && <span className="text-sm text-negative">{login.error.message}</span>}
        <button disabled={login.isPending} className="rounded bg-neutral-900 p-2 text-white">
          {login.isPending ? "Signing in..." : "Sign in"}
        </button>
      </form>
      <a href="/register" className="text-sm text-neutral-600">
        Create an account
      </a>
    </main>
  );
}
