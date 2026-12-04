"use client";

import { useEffect } from "react";
import { useRouter, usePathname } from "next/navigation";
import Link from "next/link";
import { useMe, useLogout } from "@/hooks/use-auth";

const NAV = [
  { label: "Overview",   path: "/admin" },
  { label: "Users",      path: "/admin/users" },
  { label: "Workspaces", path: "/admin/workspaces" },
];

export default function AdminLayout({ children }) {
  const router   = useRouter();
  const pathname = usePathname();
  const { data: me, isError, isLoading } = useMe();
  const logout = useLogout();

  useEffect(() => {
    if (isError) router.push("/login");
  }, [isError, router]);

  useEffect(() => {
    if (me && !me.is_superadmin) router.push("/dashboard");
  }, [me, router]);

  if (isLoading) return <div className="p-8 text-neutral-500">Loading...</div>;
  if (!me || !me.is_superadmin) return null;

  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-52 flex-col border-r bg-neutral-900 p-4 md:flex">
        <div className="mb-6">
          <p className="text-xs font-semibold uppercase tracking-widest text-neutral-400 mb-1">Admin Panel</p>
          <p className="text-sm text-white truncate">{me.full_name}</p>
        </div>
        <nav className="flex flex-col gap-1 text-sm flex-1">
          {NAV.map(({ label, path }) => (
            <Link
              key={path}
              href={path}
              className={`rounded px-3 py-2 transition-colors ${
                pathname === path
                  ? "bg-white text-neutral-900 font-semibold"
                  : "text-neutral-300 hover:bg-neutral-700 hover:text-white"
              }`}
            >
              {label}
            </Link>
          ))}
        </nav>
        <div className="mt-auto flex flex-col gap-2 text-sm">
          <Link href="/dashboard" className="rounded px-3 py-2 text-neutral-400 hover:text-white">
            ← Back to App
          </Link>
          <button
            onClick={() => logout.mutate()}
            className="rounded px-3 py-2 text-left text-neutral-400 hover:text-white"
          >
            Sign out
          </button>
        </div>
      </aside>
      <div className="flex flex-1 flex-col bg-neutral-50">
        <header className="border-b bg-white px-6 py-3 flex items-center justify-between">
          <span className="text-sm font-semibold text-neutral-700">Family Money Manager — Admin</span>
          <span className="rounded bg-red-100 px-2 py-0.5 text-xs font-semibold text-red-700">SUPERADMIN</span>
        </header>
        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
