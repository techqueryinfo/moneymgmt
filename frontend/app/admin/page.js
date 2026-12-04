"use client";

import { useAdminStats } from "@/features/admin/hooks";

function StatCard({ label, value, sub, color = "blue" }) {
  const colors = {
    blue:   "bg-blue-50  border-blue-200  text-blue-700",
    green:  "bg-green-50 border-green-200 text-green-700",
    red:    "bg-red-50   border-red-200   text-red-700",
    purple: "bg-purple-50 border-purple-200 text-purple-700",
  };
  return (
    <div className={`rounded-lg border p-5 ${colors[color]}`}>
      <p className="text-sm font-medium opacity-70">{label}</p>
      <p className="text-3xl font-bold mt-1">{value ?? "—"}</p>
      {sub && <p className="text-xs mt-1 opacity-60">{sub}</p>}
    </div>
  );
}

export default function AdminOverviewPage() {
  const { data, isLoading } = useAdminStats();

  if (isLoading) return <div className="text-neutral-500">Loading...</div>;

  return (
    <div className="flex flex-col gap-6 max-w-4xl">
      <h1 className="text-xl font-semibold text-neutral-800">Overview</h1>

      <section>
        <h2 className="text-sm font-semibold uppercase tracking-wide text-neutral-500 mb-3">Users</h2>
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          <StatCard label="Total Users"    value={data?.total_users}    color="blue" />
          <StatCard label="Active"         value={data?.active_users}   color="green" />
          <StatCard label="Inactive"       value={data?.inactive_users} color="red" />
          <StatCard label="Superadmins"    value={data?.total_admins}   color="purple" />
        </div>
      </section>

      <section>
        <h2 className="text-sm font-semibold uppercase tracking-wide text-neutral-500 mb-3">Workspaces</h2>
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
          <StatCard label="Total Workspaces"   value={data?.total_workspaces}    color="blue" />
          <StatCard label="Family Workspaces"  value={data?.family_workspaces}   color="green" />
          <StatCard label="Personal Workspaces" value={data?.personal_workspaces} color="purple" />
        </div>
      </section>
    </div>
  );
}
