"use client";

import { useRef, useState } from "react";
import PageHeader from "@/components/common/PageHeader";
import { useArchiveDocument, useDocuments, useUploadDocument } from "@/features/documents/hooks";
import { downloadDocumentUrl } from "@/features/documents/api";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

const ENTITY_TYPES = ["other", "loan", "insurance", "investment", "expense", "account", "mutual_fund"];

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function DocumentsPage() {
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const [filterType, setFilterType] = useState("");
  const [uploadEntityType, setUploadEntityType] = useState("other");
  const [uploadError, setUploadError] = useState("");
  const fileRef = useRef(null);

  const params = filterType ? { entity_type: filterType } : {};
  const { data: docs, isLoading, isError } = useDocuments(workspaceId, params);
  const upload = useUploadDocument(workspaceId);
  const archive = useArchiveDocument(workspaceId);

  const handleUpload = async (e) => {
    e.preventDefault();
    setUploadError("");
    const file = fileRef.current?.files?.[0];
    if (!file) return;
    try {
      await upload.mutateAsync({ entityType: uploadEntityType, entityId: null, file });
      if (fileRef.current) fileRef.current.value = "";
    } catch (err) {
      setUploadError(err.message || "Upload failed");
    }
  };

  if (wsLoading) return <div className="text-neutral-500">Loading...</div>;

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title="Documents" />

      {/* Upload form */}
      <div className="rounded border bg-white p-4">
        <h2 className="mb-3 font-semibold text-sm">Upload Document</h2>
        <form onSubmit={handleUpload} className="flex flex-wrap gap-3 items-end">
          <div>
            <label className="block text-xs text-neutral-500 mb-1">Type</label>
            <select
              value={uploadEntityType}
              onChange={(e) => setUploadEntityType(e.target.value)}
              className="rounded border px-2 py-1 text-sm"
            >
              {ENTITY_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs text-neutral-500 mb-1">File (PDF, image, CSV — max 10 MB)</label>
            <input ref={fileRef} type="file" accept=".pdf,.jpg,.jpeg,.png,.webp,.csv,.xlsx"
              className="text-sm" required />
          </div>
          <button
            type="submit"
            disabled={upload.isPending}
            className="rounded bg-neutral-900 px-4 py-1.5 text-sm text-white disabled:opacity-50"
          >
            {upload.isPending ? "Uploading…" : "Upload"}
          </button>
          {uploadError && <p className="text-xs text-red-600 w-full">{uploadError}</p>}
        </form>
      </div>

      {/* Filter */}
      <div className="flex gap-3 items-center">
        <label className="text-sm text-neutral-600">Filter:</label>
        <select
          value={filterType}
          onChange={(e) => setFilterType(e.target.value)}
          className="rounded border px-2 py-1 text-sm"
        >
          <option value="">All types</option>
          {ENTITY_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
      </div>

      {isLoading && <div className="text-neutral-500">Loading…</div>}
      {isError && <div className="text-red-500">Failed to load documents.</div>}

      {!isLoading && (docs || []).length === 0 && (
        <div className="rounded border bg-neutral-50 p-8 text-center text-sm text-neutral-400">
          No documents uploaded yet.
        </div>
      )}

      {(docs || []).length > 0 && (
        <div className="rounded border bg-white overflow-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="border-b bg-neutral-50">
                <th className="px-4 py-2 text-left font-medium text-neutral-600">File</th>
                <th className="px-4 py-2 text-left font-medium text-neutral-600">Type</th>
                <th className="px-4 py-2 text-right font-medium text-neutral-600">Size</th>
                <th className="px-4 py-2 text-left font-medium text-neutral-600">Uploaded</th>
                <th className="px-4 py-2" />
              </tr>
            </thead>
            <tbody className="divide-y">
              {docs.map((doc) => (
                <tr key={doc.id} className="hover:bg-neutral-50">
                  <td className="px-4 py-2 font-medium max-w-xs truncate">{doc.original_filename}</td>
                  <td className="px-4 py-2 capitalize text-neutral-500">{doc.entity_type}</td>
                  <td className="px-4 py-2 text-right text-neutral-500">{formatBytes(doc.file_size)}</td>
                  <td className="px-4 py-2 text-neutral-400 whitespace-nowrap">
                    {new Date(doc.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-2 flex gap-2 justify-end">
                    <a
                      href={downloadDocumentUrl(workspaceId, doc.id)}
                      download={doc.original_filename}
                      className="text-xs text-blue-600 hover:underline"
                    >
                      Download
                    </a>
                    <button
                      onClick={() => archive.mutate(doc.id)}
                      className="text-xs text-neutral-400 hover:text-red-500"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
