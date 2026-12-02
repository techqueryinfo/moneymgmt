"use client";

import { useState } from "react";

export default function AllocationFields({ members, value, onChange, expenseAmount }) {
  const [rows, setRows] = useState(value || []);

  const update = (next) => {
    setRows(next);
    onChange(next);
  };

  const addRow = () => update([...rows, { member_id: members?.[0]?.id || "", amount: "" }]);
  const removeRow = (i) => update(rows.filter((_, idx) => idx !== i));
  const setField = (i, field, v) =>
    update(rows.map((r, idx) => (idx === i ? { ...r, [field]: v } : r)));

  const allocated = rows.reduce((sum, r) => sum + (parseFloat(r.amount) || 0), 0);
  const target = parseFloat(expenseAmount) || 0;
  const remaining = (target - allocated).toFixed(2);
  const balanced = rows.length === 0 || Math.abs(target - allocated) < 0.005;

  return (
    <div className="w-full rounded border border-neutral-200 p-3">
      <div className="mb-2 flex items-center justify-between">
        <span className="text-sm font-medium">Split between members (optional)</span>
        <button type="button" onClick={addRow} className="text-sm text-neutral-600 hover:underline">
          + Add member
        </button>
      </div>
      {rows.map((r, i) => (
        <div key={i} className="mb-2 flex items-center gap-2">
          <select value={r.member_id} onChange={(e) => setField(i, "member_id", e.target.value)} className="rounded border p-1 text-sm">
            {(members || []).map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </select>
          <input value={r.amount} onChange={(e) => setField(i, "amount", e.target.value)} placeholder="Amount" className="w-28 rounded border p-1 text-sm" />
          <button type="button" onClick={() => removeRow(i)} className="text-sm text-negative">Remove</button>
        </div>
      ))}
      {rows.length > 0 && (
        <p className={`text-sm ${balanced ? "text-positive" : "text-warning"}`}>
          {balanced ? "Balanced" : `Remaining to allocate: ${remaining}`}
        </p>
      )}
    </div>
  );
}

export function allocationsBalanced(rows, expenseAmount) {
  if (!rows || rows.length === 0) return true;
  const allocated = rows.reduce((s, r) => s + (parseFloat(r.amount) || 0), 0);
  return Math.abs((parseFloat(expenseAmount) || 0) - allocated) < 0.005;
}
