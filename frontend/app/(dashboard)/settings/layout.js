"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const TABS = [
  { label: "Categories", path: "/settings/categories" },
  { label: "Profile", path: "/settings/profile" },
  { label: "Password", path: "/settings/password" },
  { label: "Workspace", path: "/settings/workspace" },
];

export default function SettingsLayout({ children }) {
  const pathname = usePathname();
  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-xl font-semibold">Settings</h1>
      <div className="flex gap-1 border-b">
        {TABS.map((t) => (
          <Link
            key={t.path}
            href={t.path}
            className={`px-4 py-2 text-sm font-medium border-b-2 -mb-px transition-colors ${
              pathname === t.path
                ? "border-neutral-900 text-neutral-900"
                : "border-transparent text-neutral-500 hover:text-neutral-700"
            }`}
          >
            {t.label}
          </Link>
        ))}
      </div>
      <div>{children}</div>
    </div>
  );
}
