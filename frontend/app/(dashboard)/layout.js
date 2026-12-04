"use client";

import { useRouter, usePathname } from "next/navigation";
import { useEffect } from "react";
import Link from "next/link";
import { useMe, useLogout } from "@/hooks/use-auth";
import NotificationBell from "@/components/common/NotificationBell";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

const NAV = [
  { label: "Dashboard", path: "/dashboard" },
  { label: "Income", path: "/income" },
  { label: "Expenses", path: "/expenses" },
  { label: "Budgets", path: "/budgets" },
  { label: "Accounts", path: "/accounts" },
  { label: "Transfers", path: "/transfers" },
  { label: "Loans & EMI", path: "/loans" },
  { label: "Insurance & LIC", path: "/insurance" },
  { label: "Investments", path: "/investments" },
  { label: "Mutual Funds & SIP", path: "/mutual-funds" },
  { label: "Savings Goals", path: "/savings-goals" },
  { label: "Net Worth", path: "/net-worth" },
  { label: "Calendar & Reminders", path: "/calendar" },
  { label: "Reports", path: "/reports" },
  { label: "Documents", path: "/documents" },
  { label: "Family Members", path: "/family" },
  { label: "Spending Insights", path: "/insights" },
  { label: "Audit History", path: "/audit" },
  { label: "CSV Import", path: "/import" },
  { label: "Settings", path: "/settings/profile" },
];

export default function DashboardLayout({ children }) {
  const router = useRouter();
  const pathname = usePathname();
  const { data: me, isError, isLoading } = useMe();
  const logout = useLogout();
  const { workspaceId } = useEnsureWorkspace();

  useEffect(() => {
    if (isError) router.push("/login");
  }, [isError, router]);

  useEffect(() => {
    if (me?.is_superadmin) router.push("/admin");
  }, [me, router]);

  if (isLoading) return <div className="p-8 text-neutral-500">Loading...</div>;
  if (!me) return null;
  if (me.is_superadmin) return null;

  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-60 flex-col border-r bg-white p-4 md:flex">
        <h2 className="mb-4 font-semibold">Family Money Manager</h2>
        <nav className="flex flex-col gap-1 text-sm">
          {NAV.map(({ label, path }) =>
            path ? (
              <Link
                key={label}
                href={path}
                className={`rounded px-2 py-1 hover:bg-neutral-100 ${
                  pathname === path || pathname.startsWith(path + "/")
                    ? "bg-neutral-100 font-semibold text-neutral-900"
                    : "text-neutral-700"
                }`}
              >
                {label}
              </Link>
            ) : (
              <span key={label} className="rounded px-2 py-1 text-neutral-400 cursor-not-allowed">
                {label}
              </span>
            )
          )}
          {me?.is_superadmin && (
            <Link
              href="/admin"
              className="mt-2 rounded px-2 py-1 text-purple-700 font-semibold hover:bg-purple-50"
            >
              Admin Panel
            </Link>
          )}
        </nav>
      </aside>
      <div className="flex flex-1 flex-col">
        <header className="flex items-center justify-between border-b bg-white p-4">
          <span className="text-sm text-neutral-600">{me.full_name}</span>
          <div className="flex items-center gap-3">
            {workspaceId && <NotificationBell workspaceId={workspaceId} />}
            <button onClick={() => logout.mutate()} className="text-sm text-neutral-600">
              Sign out
            </button>
          </div>
        </header>
        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
