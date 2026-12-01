"use client";

export default function ConfirmDialog({ open, title, message, onConfirm, onCancel }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div className="w-full max-w-sm rounded bg-white p-6 shadow-lg">
        <p className="font-medium">{title}</p>
        {message && <p className="mt-2 text-sm text-neutral-600">{message}</p>}
        <div className="mt-5 flex justify-end gap-3">
          <button onClick={onCancel} className="rounded border px-4 py-2 text-sm">
            Cancel
          </button>
          <button onClick={onConfirm} className="rounded bg-negative px-4 py-2 text-sm text-white">
            Confirm
          </button>
        </div>
      </div>
    </div>
  );
}
