"use client";

import { useState } from "react";

export default function BudgetCategoryFields({ categories, value, onChange }) {
  const [rows, setRows] = useState(value || []);
  const update = (next) => { setRows(next); onChange(next); };
  const addRow = () => update([...rows, { category_id: categories?.[0]?.id || "", limit_amount: "" }]);
  const removeRow = (i) => update(rows.filter((_, idx) => idx !== i));
  const setField = (i, f, v) => update(rows.map((r, idx) => (idx === i ? { ...r, [f]: v } : r)));

  return (
    <div className="w-full rounded border border-neutral-200 p-3">
      <div className="mb-2 flex items-center justify-between">
        <span className="text-sm font-medium">Category limits (optional)</span>
        <button type="button" onClick={addRow} className="text-sm text-neutral-600 hover:underline">+ Add category</button>
      </div>
      {rows.map((r, i) => (
        <div key={i} className="mb-2 flex items-center gap-2">
          <select value={r.category_id} onChange={(e) => setField(i, "category_id", e.target.value)} className="rounded border p-1 text-sm">
            {(categories || []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <input value={r.limit_amount} onChange={(e) => setField(i, "limit_amount", e.target.value)} placeholder="Limit" className="w-28 rounded border p-1 text-sm" />
          <button type="button" onClick={() => removeRow(i)} className="text-sm text-negative">Remove</button>
        </div>
      ))}
    </div>
  );
}
