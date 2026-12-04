"use client";

import { API_BASE_URL } from "@/lib/constants";

export function useExportCsv() {
  const download = async (url, filename) => {
    const resp = await fetch(`${API_BASE_URL}${url}`, { credentials: "include" });
    if (!resp.ok) throw new Error("Export failed");
    const text = await resp.text();
    const blob = new Blob([text], { type: "text/csv" });
    const href = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = href;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(href);
  };
  return { download };
}
