"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { useMe, useLogout } from "@/hooks/use-auth";

const NAV = [
  "Dashboard",
  "Income",
  "Expenses",
  "Budgets",
  "Accounts",
  "Transfers",
  "Loans & EMI",
  "Insurance & LIC",
  "Investments",
  "Mutual Funds & SIP",
  "Savings Goals",
  "Net Worth",
  "Calendar & Reminders",
  "Reports",
  "Documents",
  "Family Members",
  "Settings",
];

export default function DashboardLayout({ children }) {
  const router = useRouter();
  const { data: me, isError, isLoading } = useMe();
  const logout = useLogout();

  useEffect(() => {
    if (isError) router.push("/login");
  }, [isError, router]);

  if (isLoading) return <div className="p-8 text-neutral-500">Loading...</div>;
  if (!me) return null;

  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-60 flex-col border-r bg-white p-4 md:flex">
        <h2 className="mb-4 font-semibold">Family Money Manager</h2>
        <nav className="flex flex-col gap-1 text-sm">
          {NAV.map((item) => (
            <span
              key={item}
              className="rounded px-2 py-1 text-neutral-700 hover:bg-neutral-100"
            >
              {item}
            </span>
          ))}
        </nav>
      </aside>
      <div className="flex flex-1 flex-col">
        <header className="flex items-center justify-between border-b bg-white p-4">
          <span className="text-sm text-neutral-600">{me.full_name}</span>
          <button onClick={() => logout.mutate()} className="text-sm text-neutral-600">
            Sign out
          </button>
        </header>
        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
