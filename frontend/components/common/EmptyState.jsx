export default function EmptyState({ title, description, actionLabel, onAction }) {
  return (
    <div className="flex flex-col items-center gap-3 rounded border border-dashed border-neutral-300 bg-white p-10 text-center">
      <p className="font-medium">{title}</p>
      {description && <p className="text-sm text-neutral-500">{description}</p>}
      {actionLabel && (
        <button onClick={onAction} className="mt-2 rounded bg-neutral-900 px-4 py-2 text-sm text-white">
          {actionLabel}
        </button>
      )}
    </div>
  );
}
