"use client";

import { useState } from "react";
import { useExportCsv } from "@/hooks/use-export-csv";

export default function ExportButton({ url, filename, label = "Export CSV" }) {
  const { download } = useExportCsv();
  const [loading, setLoading] = useState(false);

  const handleClick = async () => {
    setLoading(true);
    try {
      await download(url, filename);
    } catch (_) {
    } finally {
      setLoading(false);
    }
  };

  return (
    <button
      onClick={handleClick}
      disabled={loading}
      className="rounded border border-neutral-300 px-3 py-1.5 text-sm text-neutral-600 hover:bg-neutral-50 disabled:opacity-50"
    >
      {loading ? "Downloading…" : label}
    </button>
  );
}
