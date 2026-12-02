const BAR = { within: "bg-positive", near: "bg-warning", over: "bg-negative" };

export default function UtilizationBar({ line }) {
  const pct = Math.min(line.percent_used || 0, 100);
  return (
    <div>
      <div className="h-2 w-full overflow-hidden rounded bg-neutral-200">
        <div className={`h-2 ${BAR[line.status] || "bg-neutral-400"}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-neutral-500">{line.percent_used}% used</span>
    </div>
  );
}
