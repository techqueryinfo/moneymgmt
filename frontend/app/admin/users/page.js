"use client";

import { useState } from "react";
import {
  useAdminUsers,
  useActivateUser,
  useDeactivateUser,
  useMakeAdmin,
  useRemoveAdmin,
  useResetPassword,
} from "@/features/admin/hooks";

function Badge({ active }) {
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
      active ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"
    }`}>
      {active ? "Active" : "Inactive"}
    </span>
  );
}

function ResetPasswordModal({ user, onClose }) {
  const [pw, setPw] = useState("");
  const [err, setErr] = useState("");
  const reset = useResetPassword();

  const submit = async (e) => {
    e.preventDefault();
    if (pw.length < 8) { setErr("Minimum 8 characters"); return; }
    await reset.mutateAsync({ id: user.id, password: pw });
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div className="w-full max-w-sm rounded-lg bg-white p-6 shadow-xl">
        <h3 className="font-semibold mb-1">Reset Password</h3>
        <p className="text-sm text-neutral-500 mb-4">{user.email}</p>
        <form onSubmit={submit} className="flex flex-col gap-3">
          <input
            type="password" placeholder="New password (min 8 chars)"
            value={pw} onChange={(e) => setPw(e.target.value)}
            className="rounded border px-3 py-2 text-sm w-full"
            autoFocus
          />
          {err && <p className="text-xs text-red-600">{err}</p>}
          <div className="flex gap-2 justify-end">
            <button type="button" onClick={onClose}
              className="rounded border px-3 py-1.5 text-sm">Cancel</button>
            <button type="submit" disabled={reset.isPending}
              className="rounded bg-neutral-900 text-white px-3 py-1.5 text-sm disabled:opacity-50">
              {reset.isPending ? "Saving…" : "Reset"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

const PAGE = 20;

export default function AdminUsersPage() {
  const [search, setSearch]   = useState("");
  const [offset, setOffset]   = useState(0);
  const [resetUser, setResetUser] = useState(null);

  const { data, isLoading } = useAdminUsers({ search, limit: PAGE, offset });
  const activate   = useActivateUser();
  const deactivate = useDeactivateUser();
  const makeAdmin  = useMakeAdmin();
  const rmAdmin    = useRemoveAdmin();

  const total = data?.total ?? 0;
  const users = data?.items ?? [];

  return (
    <div className="flex flex-col gap-4 max-w-5xl">
      {resetUser && (
        <ResetPasswordModal user={resetUser} onClose={() => setResetUser(null)} />
      )}

      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-neutral-800">Users
          <span className="ml-2 text-sm font-normal text-neutral-400">({total})</span>
        </h1>
        <input
          value={search} onChange={(e) => { setSearch(e.target.value); setOffset(0); }}
          placeholder="Search name or email…"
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
                <th className="px-4 py-3">Name / Email</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Workspaces</th>
                <th className="px-4 py-3">Joined</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-3">
                    <p className="font-medium">{u.full_name}</p>
                    <p className="text-xs text-neutral-400">{u.email}</p>
                  </td>
                  <td className="px-4 py-3"><Badge active={u.is_active} /></td>
                  <td className="px-4 py-3">
                    {u.is_superadmin
                      ? <span className="rounded bg-purple-100 text-purple-700 text-xs px-2 py-0.5 font-semibold">Admin</span>
                      : <span className="text-neutral-500">User</span>}
                  </td>
                  <td className="px-4 py-3 text-neutral-600">{u.workspace_count}</td>
                  <td className="px-4 py-3 text-neutral-500 text-xs">
                    {new Date(u.created_at).toLocaleDateString("en-IN")}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2 justify-end flex-wrap">
                      {u.is_active ? (
                        <button onClick={() => deactivate.mutate(u.id)}
                          className="text-xs text-red-600 hover:underline">Deactivate</button>
                      ) : (
                        <button onClick={() => activate.mutate(u.id)}
                          className="text-xs text-green-600 hover:underline">Activate</button>
                      )}
                      {u.is_superadmin ? (
                        <button onClick={() => rmAdmin.mutate(u.id)}
                          className="text-xs text-purple-600 hover:underline">Remove Admin</button>
                      ) : (
                        <button onClick={() => makeAdmin.mutate(u.id)}
                          className="text-xs text-purple-600 hover:underline">Make Admin</button>
                      )}
                      <button onClick={() => setResetUser(u)}
                        className="text-xs text-neutral-600 hover:underline">Reset Pw</button>
                    </div>
                  </td>
                </tr>
              ))}
              {users.length === 0 && (
                <tr><td colSpan={6} className="px-4 py-8 text-center text-neutral-400">No users found</td></tr>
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
