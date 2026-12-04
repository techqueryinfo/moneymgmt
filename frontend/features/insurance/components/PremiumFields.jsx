"use client";

export default function PremiumFields({ register, errors }) {
  return (
    <div className="space-y-3">
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="block text-sm font-medium text-neutral-700">Period From</label>
          <input
            type="date"
            {...(register ? register("period_from") : {})}
            className="mt-1 block w-full rounded border px-3 py-2 text-sm"
          />
          {errors?.period_from && (
            <p className="mt-1 text-xs text-red-600">{errors.period_from.message}</p>
          )}
        </div>
        <div>
          <label className="block text-sm font-medium text-neutral-700">Period To</label>
          <input
            type="date"
            {...(register ? register("period_to") : {})}
            className="mt-1 block w-full rounded border px-3 py-2 text-sm"
          />
          {errors?.period_to && (
            <p className="mt-1 text-xs text-red-600">{errors.period_to.message}</p>
          )}
        </div>
      </div>
    </div>
  );
}
