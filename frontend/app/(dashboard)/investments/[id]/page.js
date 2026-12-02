"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import ConfirmDialog from "@/components/common/ConfirmDialog";
import { updateInvestmentSchema } from "@/features/investments/schemas";
import { useCloseInvestment, useInvestment, useUpdateInvestment } from "@/features/investments/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function InvestmentDetailPage() {
  const { id } = useParams();
  const { workspaceId } = useEnsureWorkspace();
  const { data: inv, isLoading } = useInvestment(workspaceId, id);
  const update = useUpdateInvestment(workspaceId, id);
  const close = useCloseInvestment(workspaceId, id);
  const [showEdit, setShowEdit] = useState(false);
  const [showClose, setShowClose] = useState(false);

  const { register, handleSubmit, reset, formState: { errors } } =
    useForm({ resolver: zodResolver(updateInvestmentSchema) });

  const onSubmit = async (data) => {
    const payload = Object.fromEntries(Object.entries(data).filter(([, v]) => v !== "" && v !== undefined));
    await update.mutateAsync(payload);
    reset();
    setShowEdit(false);
  };

  if (isLoading || !inv) return <div className="text-neutral-500">Loading...</div>;

  return (
    <div>
      <PageHeader
        title={inv.investment_name}
        action={
          inv.status === "active" ? (
            <div className="flex gap-2">
              <button onClick={() => setShowEdit((v) => !v)} className="rounded border px-3 py-1.5 text-sm">
                {showEdit ? "Cancel" : "Edit"}
              </button>
              <button onClick={() => setShowClose(true)} className="rounded bg-red-100 px-3 py-1.5 text-sm text-red-700">
                Close
              </button>
            </div>
          ) : null
        }
      />

      <div className="mb-6 grid grid-cols-2 gap-4 rounded border bg-white p-4 md:grid-cols-4">
        <div>
          <div className="text-xs text-neutral-500">Type</div>
          <div className="font-semibold uppercase">{inv.investment_type}</div>
        </div>
        <div>
          <div className="text-xs text-neutral-500">Invested</div>
          <div className="font-semibold"><Money value={inv.invested_amount} /></div>
        </div>
        <div>
          <div className="text-xs text-neutral-500">Current Value</div>
          <div className="font-semibold"><Money value={inv.current_value} /></div>
        </div>
        <div>
          <div className="text-xs text-neutral-500">Status</div>
          <StatusBadge status={inv.status} />
        </div>
        {inv.institution && (
          <div>
            <div className="text-xs text-neutral-500">Institution</div>
            <div className="font-medium">{inv.institution}</div>
          </div>
        )}
        <div>
          <div className="text-xs text-neutral-500">Purchase Date</div>
          <div className="font-medium">{inv.purchase_date}</div>
        </div>
        {inv.maturity_date && (
          <div>
            <div className="text-xs text-neutral-500">Maturity Date</div>
            <div className="font-medium">{inv.maturity_date}</div>
          </div>
        )}
        {inv.interest_rate && (
          <div>
            <div className="text-xs text-neutral-500">Interest Rate</div>
            <div className="font-medium">{inv.interest_rate}%</div>
          </div>
        )}
        {inv.projected_maturity && (
          <div>
            <div className="text-xs text-neutral-500">Projected Maturity</div>
            <div className="font-medium text-positive"><Money value={inv.projected_maturity} /></div>
          </div>
        )}
      </div>

      {showEdit && (
        <form onSubmit={handleSubmit(onSubmit)} className="mb-6 rounded border bg-white p-4 shadow-sm">
          <div className="grid grid-cols-2 gap-4 md:grid-cols-3">
            <div>
              <label className="block text-sm font-medium">Update Current Value (₹)</label>
              <input {...register("current_value")} className="mt-1 w-full rounded border px-2 py-1 text-sm" placeholder={inv.current_value} />
              {errors.current_value && <p className="text-xs text-red-600">{errors.current_value.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium">Institution</label>
              <input {...register("institution")} className="mt-1 w-full rounded border px-2 py-1 text-sm" defaultValue={inv.institution || ""} />
            </div>
            <div>
              <label className="block text-sm font-medium">Notes</label>
              <input {...register("notes")} className="mt-1 w-full rounded border px-2 py-1 text-sm" defaultValue={inv.notes || ""} />
            </div>
          </div>
          <button type="submit" disabled={update.isPending} className="mt-4 rounded bg-neutral-900 px-4 py-2 text-sm text-white disabled:opacity-50">
            {update.isPending ? "Saving..." : "Save"}
          </button>
        </form>
      )}

      <ConfirmDialog
        open={showClose}
        title="Close this investment?"
        message="This marks the investment as closed. This cannot be undone."
        onCancel={() => setShowClose(false)}
        onConfirm={() => { close.mutate(); setShowClose(false); }}
      />
    </div>
  );
}
