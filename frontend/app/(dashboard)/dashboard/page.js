"use client";

import { useMe } from "@/hooks/use-auth";

export default function DashboardPage() {
  const { data: me } = useMe();
  return (
    <div>
      <h1 className="text-2xl font-semibold">Welcome{me ? `, ${me.full_name}` : ""}</h1>
      <p className="mt-2 text-neutral-600">
        Your financial dashboard will appear here. Phase 1 adds income, expenses and budgets.
      </p>
    </div>
  );
}
