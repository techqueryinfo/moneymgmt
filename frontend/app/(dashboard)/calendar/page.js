"use client";

import { useState } from "react";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import { useCalendarEvents } from "@/features/calendar/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

const FILTERS = [
  { label: "All", value: null },
  { label: "EMI", value: "emi_due" },
  { label: "Insurance", value: "insurance_premium" },
  { label: "SIP", value: "sip_installment" },
  { label: "Goals", value: "goal_target" },
  { label: "Maturity", value: "investment_maturity" },
];

const TYPE_STYLES = {
  emi_due:             { bg: "bg-blue-100",   text: "text-blue-700",   label: "EMI" },
  insurance_premium:   { bg: "bg-purple-100", text: "text-purple-700", label: "Insurance" },
  sip_installment:     { bg: "bg-green-100",  text: "text-green-700",  label: "SIP" },
  goal_target:         { bg: "bg-orange-100", text: "text-orange-700", label: "Goal" },
  investment_maturity: { bg: "bg-teal-100",   text: "text-teal-700",   label: "Maturity" },
};

function DaysPill({ daysUntil }) {
  if (daysUntil < 0) {
    return <span className="rounded-full bg-red-100 px-2 py-0.5 text-xs font-medium text-red-700">{Math.abs(daysUntil)}d overdue</span>;
  }
  if (daysUntil === 0) {
    return <span className="rounded-full bg-green-100 px-2 py-0.5 text-xs font-medium text-green-700">Today</span>;
  }
  if (daysUntil <= 7) {
    return <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-700">in {daysUntil}d</span>;
  }
  return <span className="rounded-full bg-neutral-100 px-2 py-0.5 text-xs text-neutral-500">in {daysUntil}d</span>;
}

function groupByMonth(events) {
  const groups = {};
  for (const e of events) {
    const [year, month] = e.due_date.split("-");
    const key = `${year}-${month}`;
    if (!groups[key]) groups[key] = { label: formatMonthLabel(year, month), events: [] };
    groups[key].events.push(e);
  }
  return Object.values(groups);
}

function formatMonthLabel(year, month) {
  return new Date(year, parseInt(month) - 1, 1).toLocaleString("en-IN", { month: "long", year: "numeric" });
}

export default function CalendarPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const [activeFilter, setActiveFilter] = useState(null);
  const [months] = useState(3);

  const { data, isLoading, isError } = useCalendarEvents(workspaceId, {
    months,
    eventType: activeFilter,
  });

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (isError) return <div className="text-negative">Failed to load calendar events.</div>;

  const events = data?.events || [];
  const groups = groupByMonth(events);

  return (
    <div>
      <PageHeader title="Calendar & Reminders" />

      <div className="mb-6 flex flex-wrap gap-2">
        {FILTERS.map((f) => (
          <button
            key={f.label}
            onClick={() => setActiveFilter(f.value)}
            className={`rounded-full px-3 py-1 text-sm transition-colors ${
              activeFilter === f.value
                ? "bg-neutral-900 text-white"
                : "bg-neutral-100 text-neutral-600 hover:bg-neutral-200"
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      {events.length === 0 ? (
        <div className="rounded border bg-white p-8 text-center text-neutral-400">
          No upcoming events in the next {months} months.
        </div>
      ) : (
        <div className="space-y-6">
          {groups.map((group) => (
            <div key={group.label}>
              <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-neutral-500">
                {group.label}
              </h3>
              <div className="rounded border bg-white divide-y">
                {group.events.map((event, i) => {
                  const style = TYPE_STYLES[event.event_type] || { bg: "bg-neutral-100", text: "text-neutral-700", label: event.event_type };
                  return (
                    <div key={`${event.source_id}-${event.due_date}-${i}`} className="flex items-center justify-between px-4 py-3">
                      <div className="flex items-center gap-3">
                        <span className={`rounded px-2 py-0.5 text-xs font-medium ${style.bg} ${style.text}`}>
                          {style.label}
                        </span>
                        <span className="text-sm font-medium text-neutral-800">{event.name}</span>
                      </div>
                      <div className="flex items-center gap-4 text-sm">
                        <span className="text-neutral-500">{event.due_date}</span>
                        {event.amount && <Money value={event.amount} className="font-medium" />}
                        <DaysPill daysUntil={event.days_until} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
