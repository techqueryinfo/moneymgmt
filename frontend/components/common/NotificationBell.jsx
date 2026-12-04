"use client";

import { useEffect, useRef, useState } from "react";
import { useAlerts, useDismissAlert } from "@/features/notifications/hooks";

const SEVERITY_STYLES = {
  critical: "border-l-red-500 bg-red-50",
  warning: "border-l-yellow-500 bg-yellow-50",
  info: "border-l-blue-500 bg-blue-50",
  success: "border-l-green-500 bg-green-50",
};

const SEVERITY_DOT = {
  critical: "bg-red-500",
  warning: "bg-yellow-500",
  info: "bg-blue-500",
  success: "bg-green-500",
};

export default function NotificationBell({ workspaceId }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const { data: alerts = [] } = useAlerts(workspaceId);
  const dismiss = useDismissAlert(workspaceId);

  useEffect(() => {
    function handleClick(e) {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false);
    }
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, []);

  const count = alerts.length;

  return (
    <div className="relative" ref={ref}>
      <button
        onClick={() => setOpen((v) => !v)}
        className="relative flex h-8 w-8 items-center justify-center rounded-full text-neutral-500 hover:bg-neutral-100 hover:text-neutral-900 transition-colors"
        aria-label="Notifications"
      >
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" className="h-5 w-5">
          <path d="M10 2a6 6 0 00-6 6v2.586l-.707.707A1 1 0 004 13h12a1 1 0 00.707-1.707L16 10.586V8a6 6 0 00-6-6zM10 18a3 3 0 01-3-3h6a3 3 0 01-3 3z" />
        </svg>
        {count > 0 && (
          <span className="absolute -right-0.5 -top-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-red-500 text-[10px] font-bold text-white">
            {count > 9 ? "9+" : count}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 top-10 z-50 w-80 rounded-lg border bg-white shadow-xl sm:w-96">
          <div className="flex items-center justify-between border-b px-4 py-3">
            <h3 className="font-semibold text-neutral-900">Notifications</h3>
            {count > 0 && (
              <span className="rounded-full bg-neutral-100 px-2 py-0.5 text-xs text-neutral-600">
                {count} active
              </span>
            )}
          </div>

          <div className="max-h-96 overflow-y-auto">
            {count === 0 ? (
              <div className="px-4 py-8 text-center text-sm text-neutral-400">
                No new notifications
              </div>
            ) : (
              <ul className="divide-y">
                {alerts.map((alert) => (
                  <li
                    key={alert.alert_key}
                    className={`flex gap-3 border-l-4 p-4 ${SEVERITY_STYLES[alert.severity] || "border-l-neutral-200 bg-white"}`}
                  >
                    <div className="mt-1 flex-shrink-0">
                      <span className={`block h-2 w-2 rounded-full ${SEVERITY_DOT[alert.severity] || "bg-neutral-400"}`} />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-neutral-900 leading-tight">{alert.title}</p>
                      <p className="mt-0.5 text-xs text-neutral-500 leading-snug">{alert.body}</p>
                    </div>
                    <button
                      onClick={() => dismiss.mutate(alert.alert_key)}
                      className="flex-shrink-0 text-neutral-300 hover:text-neutral-500 transition-colors"
                      aria-label="Dismiss"
                      title="Dismiss"
                    >
                      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" className="h-4 w-4">
                        <path d="M6.28 5.22a.75.75 0 00-1.06 1.06L8.94 10l-3.72 3.72a.75.75 0 101.06 1.06L10 11.06l3.72 3.72a.75.75 0 101.06-1.06L11.06 10l3.72-3.72a.75.75 0 00-1.06-1.06L10 8.94 6.28 5.22z" />
                      </svg>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
