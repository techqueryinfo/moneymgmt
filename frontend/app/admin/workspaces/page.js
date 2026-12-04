"use client";

import { useState } from "react";
import { useAdminWorkspaces } from "@/features/admin/hooks";

const PAGE = 20;

export default function AdminWorkspacesPage() {
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);

  const { data, isLoading } = useAdminWorkspaces({ search, limit: PAGE, offset });
  const total      = data?.total ?? 0;
  const workspaces = data?.items ?? [];

  return (
    <div className="flex flex-col gap-4 max-w-5xl">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-neutral-800">Workspaces
          <span className="ml-2 text-sm font-normal text-neutral-400">({total})</span>
        </h1>
        <input
          value={search} onChange={(e) => { setSearch(e.target.value); setOffset(0); }}
          placeholder="Search workspace name…"
          className="rounded border px-3 py-1.5 text-sm w-64"
        />
      </div>

      {isLoading ? (
        <div className="text-neutral-500">Loading...</div>
      ) : (
        <div className="rounded border bg-white overflow-auto">
          <table className="w-full text-sm">
            <thead className="bg-neutral-50 text-left text-xs uppercase tracking-wide text-neutral-500">
              <tr>
                <th className="px-4 py-3">Workspace</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Owner</th>
                <th className="px-4 py-3">Members</th>
                <th className="px-4 py-3">Currency</th>
                <th className="px-4 py-3">Created</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {workspaces.map((ws) => (
                <tr key={ws.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-3">
                    <p className="font-medium">{ws.name}</p>
                    <p className="text-xs text-neutral-400">{ws.id}</p>
                  </td>
                  <td className="px-4 py-3">
                    <span className={`rounded px-2 py-0.5 text-xs font-semibold ${
                      ws.type === "family"
                        ? "bg-blue-100 text-blue-700"
                        : "bg-neutral-100 text-neutral-600"
                    }`}>
                      {ws.type}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-neutral-600">{ws.owner_email}</td>
                  <td className="px-4 py-3 text-neutral-600">{ws.member_count}</td>
                  <td className="px-4 py-3 text-neutral-500">{ws.currency}</td>
                  <td className="px-4 py-3 text-neutral-500 text-xs">
                    {new Date(ws.created_at).toLocaleDateString("en-IN")}
                  </td>
                </tr>
              ))}
              {workspaces.length === 0 && (
                <tr><td colSpan={6} className="px-4 py-8 text-center text-neutral-400">No workspaces found</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {total > PAGE && (
        <div className="flex items-center gap-4 text-sm text-neutral-600">
          <button disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - PAGE))}
            className="rounded border px-3 py-1 disabled:opacity-40">Previous</button>
          <span>{offset + 1}–{Math.min(offset + PAGE, total)} of {total}</span>
          <button disabled={offset + PAGE >= total}
            onClick={() => setOffset(offset + PAGE)}
            className="rounded border px-3 py-1 disabled:opacity-40">Next</button>
        </div>
      )}
    </div>
  );
}
