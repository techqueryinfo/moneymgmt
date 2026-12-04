"use client";

import { useRef, useState } from "react";
import PageHeader from "@/components/common/PageHeader";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";
import { API_BASE_URL } from "@/lib/constants";

const IMPORT_TYPES = [
  {
    id: "income",
    label: "Income",
    endpoint: (ws) => `/api/v1/workspaces/${ws}/import/income`,
    columns: "name, income_type, amount, status, received_date (or expected_date)",
    sample: "name,income_type,amount,status,received_date\nNovember Salary,salary,50000,received,2026-11-01\nFreelance Project,freelance,15000,expected,",
  },
  {
    id: "expenses",
    label: "Expenses",
    endpoint: (ws) => `/api/v1/workspaces/${ws}/import/expenses`,
    columns: "category_id (UUID), amount, expense_date, status",
    sample: "category_id,amount,expense_date,status,description\n<uuid>,1200,2026-11-05,paid,Groceries\n<uuid>,5000,2026-11-01,planned,",
  },
];

function ImportResult({ result }) {
  if (!result) return null;
  const { imported, errors, preview } = result;
  return (
    <div className="rounded border p-4 bg-white mt-4">
      <p className={`font-semibold ${errors?.length ? "text-red-600" : "text-green-700"}`}>
        {errors?.length
          ? `${errors.length} validation error(s) — no data was imported`
          : `${imported} row(s) imported successfully`}
      </p>
      {errors?.length > 0 && (
        <ul className="mt-2 list-disc pl-5 text-sm text-red-600 space-y-1">
          {errors.map((e, i) => <li key={i}>{e}</li>)}
        </ul>
      )}
      {preview?.length > 0 && (
        <div className="mt-3">
          <p className="text-xs text-neutral-500 mb-1">Preview (first {preview.length} rows):</p>
          <pre className="text-xs bg-neutral-50 rounded p-2 overflow-auto">
            {JSON.stringify(preview, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

export default function ImportPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const [selected, setSelected] = useState("income");
  const [dryRun, setDryRun] = useState(true);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const fileRef = useRef(null);

  const importType = IMPORT_TYPES.find((t) => t.id === selected);

  const handleImport = async (e) => {
    e.preventDefault();
    setError("");
    setResult(null);
    const file = fileRef.current?.files?.[0];
    if (!file || !workspaceId) return;
    setLoading(true);
    try {
      const url = `${API_BASE_URL}${importType.endpoint(workspaceId)}?dry_run=${dryRun}`;
      const formData = new FormData();
      formData.append("file", file);
      const resp = await fetch(url, { method: "POST", credentials: "include", body: formData });
      const data = await resp.json();
      setResult(data);
      if (!dryRun && data.imported > 0 && fileRef.current) {
        fileRef.current.value = "";
      }
    } catch (err) {
      setError(err.message || "Import failed");
    } finally {
      setLoading(false);
    }
  };

  if (wsLoading) return <div className="text-neutral-500">Loading...</div>;

  return (
    <div className="flex flex-col gap-6 max-w-2xl">
      <PageHeader title="CSV Bulk Import" />

      <div className="rounded border bg-white p-4">
        <div className="flex gap-2 mb-4">
          {IMPORT_TYPES.map((t) => (
            <button
              key={t.id}
              onClick={() => { setSelected(t.id); setResult(null); }}
              className={`rounded px-3 py-1.5 text-sm font-medium transition-colors ${
                selected === t.id ? "bg-neutral-900 text-white" : "bg-neutral-100 text-neutral-600 hover:bg-neutral-200"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        <div className="mb-4 rounded bg-neutral-50 p-3 text-xs text-neutral-600">
          <p className="font-medium mb-1">Required columns:</p>
          <code>{importType.columns}</code>
          <details className="mt-2">
            <summary className="cursor-pointer text-neutral-400 hover:text-neutral-600">Show sample CSV</summary>
            <pre className="mt-1 text-xs">{importType.sample}</pre>
          </details>
        </div>

        <form onSubmit={handleImport} className="flex flex-col gap-4">
          <div>
            <label className="block text-sm font-medium mb-1">CSV File</label>
            <input ref={fileRef} type="file" accept=".csv,text/csv" className="text-sm" required />
          </div>
          <label className="flex items-center gap-2 text-sm cursor-pointer">
            <input
              type="checkbox"
              checked={dryRun}
              onChange={(e) => { setDryRun(e.target.checked); setResult(null); }}
            />
            <span>Dry run (validate only, do not save)</span>
          </label>
          {error && <p className="text-sm text-red-600">{error}</p>}
          <button
            type="submit"
            disabled={loading}
            className={`rounded px-4 py-2 text-sm text-white disabled:opacity-50 ${
              dryRun ? "bg-blue-600 hover:bg-blue-700" : "bg-green-700 hover:bg-green-800"
            }`}
          >
            {loading ? "Processing…" : dryRun ? "Validate CSV" : "Import Data"}
          </button>
        </form>
      </div>

      <ImportResult result={result} />
    </div>
  );
}
