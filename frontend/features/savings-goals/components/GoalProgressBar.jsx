import Money from "@/components/common/Money";

export default function GoalProgressBar({ goal }) {
  const pct = Math.min(parseFloat(goal.progress_pct || 0), 100);
  const daysLeft = goal.days_left;

  return (
    <div>
      <div className="mb-1 flex items-center justify-between text-sm">
        <span>
          <Money value={goal.contributed || 0} /> of <Money value={goal.target_amount} />
        </span>
        <span className="text-neutral-500 text-xs">
          {daysLeft > 0 ? `${daysLeft} days left` : daysLeft === 0 ? "Due today" : "Overdue"}
        </span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-neutral-200">
        <div
          className={`h-2 rounded-full transition-all ${pct >= 100 ? "bg-green-500" : "bg-primary"}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <div className="mt-1 text-xs text-neutral-500">{pct.toFixed(1)}% complete</div>
    </div>
  );
}
