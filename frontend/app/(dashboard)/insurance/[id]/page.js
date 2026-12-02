"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useParams } from "next/navigation";
import ConfirmDialog from "@/components/common/ConfirmDialog";
import DataTable from "@/components/common/DataTable";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import PremiumFields from "@/features/insurance/components/PremiumFields";
import { premiumSchema } from "@/features/insurance/schemas";
import {
  usePolicy,
  usePolicyPayments,
  useRecordPremium,
  useReversePremium,
} from "@/features/insurance/hooks";
import { useAccounts } from "@/features/accounts/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

export default function InsuranceDetailPage() {
  const { id } = useParams();
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const [reverseId, setReverseId] = useState(null);

  const { data: policy, isLoading } = usePolicy(workspaceId, id);
  const { data: payments } = usePolicyPayments(workspaceId, id);
  const { data: accounts } = useAccounts(workspaceId);

  const recordPrem = useRecordPremium(workspaceId, id);
  const reversePrem = useReversePremium(workspaceId, id);

  const form = useForm({ resolver: zodResolver(premiumSchema) });
  const accById = Object.fromEntries((accounts || []).map((a) => [a.id, a.name]));

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (!policy) return <div className="text-negative">Policy not found.</div>;

  const onSubmit = async (data) => {
    await recordPrem.mutateAsync(data);
    form.reset();
  };

  const paymentColumns = [
    { key: "payment_date", header: "Date" },
    { key: "amount", header: "Amount", render: (r) => <Money value={r.amount} /> },
    { key: "period_from", header: "Period From", render: (r) => r.period_from || "—" },
    { key: "period_to", header: "Period To", render: (r) => r.period_to || "—" },
    { key: "account_id", header: "Account", render: (r) => accById[r.account_id] || "—" },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    { key: "actions", header: "", render: (r) =>
      r.status === "recorded" ? (
        <button onClick={() => setReverseId(r.id)} className="text-sm text-neutral-500 hover:text-negative">
          Reverse
        </button>
      ) : null
    },
  ];

  return (
    <div>
      <PageHeader title={`${policy.policy_name} — ${policy.provider}`} />

      <div className="mb-6 grid grid-cols-2 gap-4 rounded border bg-white p-4 md:grid-cols-4">
        <div>
          <div className="text-xs text-neutral-500">Type</div>
          <div className="text-sm font-semibold uppercase">{policy.policy_type}</div>
        </div>
        <div>
          <div className="text-xs text-neutral-500">Premium</div>
          <div className="text-lg font-semibold">
            <Money value={policy.premium_amount} />
            <span className="ml-1 text-xs text-neutral-500">/ {policy.premium_frequency.replace("_", " ")}</span>
          </div>
        </div>
        {policy.sum_assured && (
          <div>
            <div className="text-xs text-neutral-500">Sum Assured</div>
            <div className="text-lg font-semibold"><Money value={policy.sum_assured} /></div>
          </div>
        )}
        <div>
          <div className="text-xs text-neutral-500">Status</div>
          <div className="mt-1"><StatusBadge status={policy.status} /></div>
        </div>
      </div>

      {policy.nominee_name && (
        <div className="mb-4 text-sm text-neutral-600">
          Nominee: <span className="font-medium">{policy.nominee_name}</span>
          {policy.nominee_relationship && ` (${policy.nominee_relationship})`}
        </div>
      )}

      <form onSubmit={form.handleSubmit(onSubmit)} className="mb-6 rounded border bg-white p-4">
        <h3 className="mb-3 text-sm font-semibold">Record Premium Payment</h3>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
          <div>
            <label className="block text-sm font-medium">Amount (₹)</label>
            <input {...form.register("amount")} className="mt-1 w-full rounded border px-2 py-1 text-sm" placeholder={policy.premium_amount} />
            {form.formState.errors.amount && <p className="text-xs text-red-600">{form.formState.errors.amount.message}</p>}
          </div>
          <div>
            <label className="block text-sm font-medium">Date</label>
            <input type="date" {...form.register("payment_date")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
          </div>
          <div>
            <label className="block text-sm font-medium">Account</label>
            <select {...form.register("account_id")} className="mt-1 w-full rounded border px-2 py-1 text-sm">
              <option value="">Select</option>
              {(accounts || []).map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
            </select>
            {form.formState.errors.account_id && <p className="text-xs text-red-600">{form.formState.errors.account_id.message}</p>}
          </div>
          <PremiumFields register={form.register} errors={form.formState.errors} />
        </div>
        <button type="submit" disabled={recordPrem.isPending} className="mt-3 rounded bg-primary px-4 py-1.5 text-sm text-white disabled:opacity-50">
          {recordPrem.isPending ? "Saving..." : "Record Premium"}
        </button>
      </form>

      <h3 className="mb-3 text-sm font-semibold text-neutral-700">Premium History</h3>
      <DataTable columns={paymentColumns} rows={payments || []} />

      <ConfirmDialog
        open={!!reverseId}
        message="Reverse this premium payment? The account balance will be restored."
        onConfirm={async () => { await reversePrem.mutateAsync(reverseId); setReverseId(null); }}
        onCancel={() => setReverseId(null)}
      />
    </div>
  );
}
