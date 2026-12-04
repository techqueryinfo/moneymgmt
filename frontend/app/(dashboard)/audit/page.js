"use client";

import { useState } from "react";
import PageHeader from "@/components/common/PageHeader";
import { useAuditLog } from "@/features/audit/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

const ENTITY_TYPES = ["", "loan", "income", "expense", "investment", "mutual_fund", "insurance", "account", "savings_goal"];

function ActionBadge({ action }) {
  const colors = {
    create: "bg-green-100 text-green-700",
    update: "bg-blue-100 text-blue-700",
    delete: "bg-red-100 text-red-700",
    pay: "bg-purple-100 text-purple-700",
    close: "bg-neutral-100 text-neutral-600",
  };
  const cls = colors[action] || "bg-neutral-100 text-neutral-500";
  return <span className={`rounded px-2 py-0.5 text-xs font-medium ${cls}`}>{action}</span>;
}

export default function AuditLogPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const [entityType, setEntityType] = useState("");
  const [offset, setOffset] = useState(0);
  const limit = 50;

  const params = { limit, offset };
  if (entityType) params.entity_type = entityType;

  const { data, isLoading, isError } = useAuditLog(workspaceId, params);

  if (wsLoading) return <div className="text-neutral-500">Loading...</div>;

  const items = data?.items || [];
  const total = data?.total || 0;

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Audit History" />
      <div className="flex gap-3 items-center">
        <label className="text-sm text-neutral-600">Filter by type:</label>
        <select
          value={entityType}
          onChange={(e) => { setEntityType(e.target.value); setOffset(0); }}
          className="rounded border px-2 py-1 text-sm"
        >
          {ENTITY_TYPES.map((t) => (
            <option key={t} value={t}>{t || "All"}</option>
          ))}
        </select>
        <span className="text-sm text-neutral-400">{total} total entries</span>
      </div>

      {isLoading && <div className="text-neutral-500">Loading...</div>}
      {isError && <div className="text-red-500">Failed to load audit log.</div>}

      {!isLoading && items.length === 0 && (
        <div className="rounded border bg-neutral-50 p-8 text-center text-sm text-neutral-400">
          No audit entries found.
        </div>
      )}

      {items.length > 0 && (
        <div className="rounded border bg-white overflow-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="border-b bg-neutral-50">
                <th className="px-4 py-2 text-left font-medium text-neutral-600">When</th>
                <th className="px-4 py-2 text-left font-medium text-neutral-600">Entity</th>
                <th className="px-4 py-2 text-left font-medium text-neutral-600">Action</th>
                <th className="px-4 py-2 text-left font-medium text-neutral-600">Entity ID</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {items.map((item) => (
                <tr key={item.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-2 text-neutral-500 whitespace-nowrap">
                    {new Date(item.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-2 font-medium capitalize">{item.entity_type}</td>
                  <td className="px-4 py-2"><ActionBadge action={item.action} /></td>
                  <td className="px-4 py-2 text-xs text-neutral-400 font-mono">
                    {item.entity_id.slice(0, 8)}…
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {total > limit && (
        <div className="flex gap-2 justify-end">
          <button
            disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - limit))}
            className="rounded border px-3 py-1 text-sm disabled:opacity-40"
          >
            Previous
          </button>
          <span className="px-2 py-1 text-sm text-neutral-500">
            {offset + 1}–{Math.min(offset + limit, total)} of {total}
          </span>
          <button
            disabled={offset + limit >= total}
            onClick={() => setOffset(offset + limit)}
            className="rounded border px-3 py-1 text-sm disabled:opacity-40"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
