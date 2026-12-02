"use client";

export default function LoanPaymentFields({ register, errors, watch }) {
  const total = parseFloat(watch?.("total_amount") || "0");
  const principal = parseFloat(watch?.("principal_amount") || "0");
  const interest = parseFloat(watch?.("interest_amount") || "0");
  const splitExceedsTotal = principal + interest > total + 0.01;

  return (
    <div className="space-y-3">
      <div>
        <label className="block text-sm font-medium text-neutral-700">Total Amount</label>
        <input
          type="text"
          {...(register ? register("total_amount") : {})}
          className="mt-1 block w-full rounded border px-3 py-2 text-sm"
          placeholder="e.g. 8718.00"
        />
        {errors?.total_amount && (
          <p className="mt-1 text-xs text-red-600">{errors.total_amount.message}</p>
        )}
      </div>
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="block text-sm font-medium text-neutral-700">Principal Portion</label>
          <input
            type="text"
            {...(register ? register("principal_amount") : {})}
            className="mt-1 block w-full rounded border px-3 py-2 text-sm"
            placeholder="e.g. 1635.00"
          />
          {errors?.principal_amount && (
            <p className="mt-1 text-xs text-red-600">{errors.principal_amount.message}</p>
          )}
        </div>
        <div>
          <label className="block text-sm font-medium text-neutral-700">Interest Portion</label>
          <input
            type="text"
            {...(register ? register("interest_amount") : {})}
            className="mt-1 block w-full rounded border px-3 py-2 text-sm"
            placeholder="e.g. 7083.00"
          />
          {errors?.interest_amount && (
            <p className="mt-1 text-xs text-red-600">{errors.interest_amount.message}</p>
          )}
        </div>
      </div>
      {splitExceedsTotal && (
        <p className="text-xs text-red-600">
          Principal + Interest ({(principal + interest).toFixed(2)}) cannot exceed Total Amount ({total.toFixed(2)})
        </p>
      )}
    </div>
  );
}
