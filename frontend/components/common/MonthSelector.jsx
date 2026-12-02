"use client";

function shift(month, delta) {
  const [y, m] = month.split("-").map(Number);
  const d = new Date(y, m - 1 + delta, 1);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

export default function MonthSelector({ month, onChange }) {
  return (
    <div className="flex items-center gap-3">
      <button onClick={() => onChange(shift(month, -1))} className="rounded border px-2 py-1 text-sm">←</button>
      <span className="text-sm font-medium">{month}</span>
      <button onClick={() => onChange(shift(month, 1))} className="rounded border px-2 py-1 text-sm">→</button>
    </div>
  );
}
