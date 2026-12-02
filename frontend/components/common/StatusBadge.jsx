const COLORS = {
  expected: "bg-amber-100 text-amber-800",
  planned: "bg-amber-100 text-amber-800",
  received: "bg-green-100 text-green-800",
  paid: "bg-green-100 text-green-800",
  completed: "bg-green-100 text-green-800",
  reversed: "bg-neutral-200 text-neutral-600",
  cancelled: "bg-neutral-200 text-neutral-600",
};

export default function StatusBadge({ status }) {
  const cls = COLORS[status] || "bg-neutral-100 text-neutral-700";
  return <span className={`rounded px-2 py-0.5 text-xs font-medium ${cls}`}>{status}</span>;
}
