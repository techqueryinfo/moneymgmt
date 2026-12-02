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
import AmortizationTable from "@/features/loans/components/AmortizationTable";
import LoanPaymentFields from "@/features/loans/components/LoanPaymentFields";
import { paymentSchema, prepaymentSchema, rateChangeSchema, balanceOverrideSchema } from "@/features/loans/schemas";
import {
  useLoan,
  useLoanPayments,
  useLoanPrepayments,
  useLoanSchedule,
  useRateChanges,
  useBalanceOverrides,
  useRecordPayment,
  useReversePayment,
  useRecordPrepayment,
  useReversePrepayment,
  useRecordRateChange,
  useRecordBalanceOverride,
} from "@/features/loans/hooks";
import { useAccounts } from "@/features/accounts/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

const TABS = ["Payments", "Prepayments", "Schedule", "Rate & Balance"];

export default function LoanDetailPage() {
  const { id } = useParams();
  const { workspaceId, isLoading: wsLoading } = useEnsureWorkspace();
  const [tab, setTab] = useState(0);
  const [reverseId, setReverseId] = useState(null);
  const [reversePrepayId, setReversePrepayId] = useState(null);

  const { data: loan, isLoading } = useLoan(workspaceId, id);
  const { data: payments } = useLoanPayments(workspaceId, id);
  const { data: prepayments } = useLoanPrepayments(workspaceId, id);
  const { data: schedule } = useLoanSchedule(workspaceId, id);
  const { data: rateChanges } = useRateChanges(workspaceId, id);
  const { data: balanceOverrides } = useBalanceOverrides(workspaceId, id);
  const { data: accounts } = useAccounts(workspaceId);

  const recordPay = useRecordPayment(workspaceId, id);
  const reversePay = useReversePayment(workspaceId, id);
  const recordPrepay = useRecordPrepayment(workspaceId, id);
  const reversePrepay = useReversePrepayment(workspaceId, id);
  const recordRate = useRecordRateChange(workspaceId, id);
  const recordOverride = useRecordBalanceOverride(workspaceId, id);

  const payForm = useForm({ resolver: zodResolver(paymentSchema) });
  const prepayForm = useForm({ resolver: zodResolver(prepaymentSchema) });
  const rateForm = useForm({ resolver: zodResolver(rateChangeSchema) });
  const overrideForm = useForm({ resolver: zodResolver(balanceOverrideSchema) });

  const accById = Object.fromEntries((accounts || []).map((a) => [a.id, a.name]));

  if (wsLoading || isLoading) return <div className="text-neutral-500">Loading...</div>;
  if (!loan) return <div className="text-negative">Loan not found.</div>;

  const paymentColumns = [
    { key: "payment_date", header: "Date" },
    { key: "total_amount", header: "Total", render: (r) => <Money value={r.total_amount} /> },
    { key: "principal_amount", header: "Principal", render: (r) => <Money value={r.principal_amount} /> },
    { key: "interest_amount", header: "Interest", render: (r) => <Money value={r.interest_amount} /> },
    { key: "account_id", header: "Account", render: (r) => accById[r.account_id] || "—" },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    { key: "actions", header: "", render: (r) =>
      r.status === "recorded" ? (
        <button onClick={() => setReverseId(r.id)} className="text-sm text-neutral-500 hover:text-negative">Reverse</button>
      ) : null
    },
  ];

  const prepayColumns = [
    { key: "payment_date", header: "Date" },
    { key: "amount", header: "Amount", render: (r) => <Money value={r.amount} /> },
    { key: "account_id", header: "Account", render: (r) => accById[r.account_id] || "—" },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    { key: "actions", header: "", render: (r) =>
      r.status === "recorded" ? (
        <button onClick={() => setReversePrepayId(r.id)} className="text-sm text-neutral-500 hover:text-negative">Reverse</button>
      ) : null
    },
  ];

  return (
    <div>
      <PageHeader title={`${loan.loan_name} — ${loan.lender}`} />

      <div className="mb-6 grid grid-cols-2 gap-4 rounded border bg-white p-4 md:grid-cols-4">
        <div>
          <div className="text-xs text-neutral-500">Outstanding</div>
          <div className="text-lg font-semibold"><Money value={loan.outstanding_principal} /></div>
        </div>
        <div>
          <div className="text-xs text-neutral-500">EMI</div>
          <div className="text-lg font-semibold">{loan.emi_amount ? <Money value={loan.emi_amount} /> : "—"}</div>
        </div>
        <div>
          <div className="text-xs text-neutral-500">Rate</div>
          <div className="text-lg font-semibold">{loan.current_rate}%</div>
        </div>
        <div>
          <div className="text-xs text-neutral-500">Status</div>
          <div className="mt-1"><StatusBadge status={loan.status} /></div>
        </div>
      </div>

      <div className="mb-4 flex gap-2 border-b">
        {TABS.map((t, i) => (
          <button
            key={t}
            onClick={() => setTab(i)}
            className={`px-4 py-2 text-sm ${tab === i ? "border-b-2 border-primary font-semibold text-primary" : "text-neutral-500"}`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === 0 && (
        <div className="space-y-6">
          <form onSubmit={payForm.handleSubmit(async (data) => { await recordPay.mutateAsync(data); payForm.reset(); })}
            className="rounded border bg-white p-4">
            <h3 className="mb-3 text-sm font-semibold">Record Payment</h3>
            <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
              <LoanPaymentFields register={payForm.register} errors={payForm.formState.errors} watch={payForm.watch} />
              <div>
                <label className="block text-sm font-medium">Date</label>
                <input type="date" {...payForm.register("payment_date")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              </div>
              <div>
                <label className="block text-sm font-medium">Account</label>
                <select {...payForm.register("account_id")} className="mt-1 w-full rounded border px-2 py-1 text-sm">
                  <option value="">Select account</option>
                  {(accounts || []).map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
                </select>
              </div>
            </div>
            <button type="submit" disabled={recordPay.isPending} className="mt-3 rounded bg-primary px-4 py-1.5 text-sm text-white disabled:opacity-50">
              {recordPay.isPending ? "Saving..." : "Record"}
            </button>
          </form>
          <DataTable columns={paymentColumns} rows={payments || []} />
        </div>
      )}

      {tab === 1 && (
        <div className="space-y-6">
          <form onSubmit={prepayForm.handleSubmit(async (data) => { await recordPrepay.mutateAsync(data); prepayForm.reset(); })}
            className="rounded border bg-white p-4">
            <h3 className="mb-3 text-sm font-semibold">Record Prepayment</h3>
            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="block text-sm font-medium">Amount (₹)</label>
                <input {...prepayForm.register("amount")} className="mt-1 w-full rounded border px-2 py-1 text-sm" placeholder="50000" />
                {prepayForm.formState.errors.amount && <p className="text-xs text-red-600">{prepayForm.formState.errors.amount.message}</p>}
              </div>
              <div>
                <label className="block text-sm font-medium">Date</label>
                <input type="date" {...prepayForm.register("payment_date")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
              </div>
              <div>
                <label className="block text-sm font-medium">Account</label>
                <select {...prepayForm.register("account_id")} className="mt-1 w-full rounded border px-2 py-1 text-sm">
                  <option value="">Select</option>
                  {(accounts || []).map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
                </select>
              </div>
            </div>
            <button type="submit" disabled={recordPrepay.isPending} className="mt-3 rounded bg-primary px-4 py-1.5 text-sm text-white disabled:opacity-50">
              {recordPrepay.isPending ? "Saving..." : "Record"}
            </button>
          </form>
          <DataTable columns={prepayColumns} rows={prepayments || []} />
        </div>
      )}

      {tab === 2 && <AmortizationTable data={schedule} />}

      {tab === 3 && (
        <div className="space-y-8">
          <div>
            <h3 className="mb-3 text-sm font-semibold text-neutral-700">Rate Changes</h3>
            <table className="mb-4 w-full text-sm">
              <thead><tr className="bg-neutral-100 text-left">
                <th className="px-3 py-2">Date</th><th className="px-3 py-2">Old Rate</th><th className="px-3 py-2">New Rate</th><th className="px-3 py-2">Notes</th>
              </tr></thead>
              <tbody>{(rateChanges || []).map((rc) => (
                <tr key={rc.id} className="border-t">
                  <td className="px-3 py-1">{rc.effective_date}</td>
                  <td className="px-3 py-1">{rc.old_rate}%</td>
                  <td className="px-3 py-1">{rc.new_rate}%</td>
                  <td className="px-3 py-1 text-neutral-500">{rc.notes || "—"}</td>
                </tr>
              ))}</tbody>
            </table>
            <form onSubmit={rateForm.handleSubmit(async (data) => { await recordRate.mutateAsync(data); rateForm.reset(); })}
              className="rounded border bg-white p-4">
              <h4 className="mb-3 text-sm font-semibold">Record Rate Change</h4>
              <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                <div>
                  <label className="block text-sm font-medium">Old Rate %</label>
                  <input {...rateForm.register("old_rate")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
                </div>
                <div>
                  <label className="block text-sm font-medium">New Rate %</label>
                  <input {...rateForm.register("new_rate")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
                </div>
                <div>
                  <label className="block text-sm font-medium">Effective Date</label>
                  <input type="date" {...rateForm.register("effective_date")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
                </div>
                <div>
                  <label className="block text-sm font-medium">Notes</label>
                  <input {...rateForm.register("notes")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
                </div>
              </div>
              <button type="submit" disabled={recordRate.isPending} className="mt-3 rounded bg-primary px-4 py-1.5 text-sm text-white disabled:opacity-50">
                {recordRate.isPending ? "Saving..." : "Record Rate Change"}
              </button>
            </form>
          </div>

          <div>
            <h3 className="mb-3 text-sm font-semibold text-neutral-700">Lender Balance Overrides</h3>
            <table className="mb-4 w-full text-sm">
              <thead><tr className="bg-neutral-100 text-left">
                <th className="px-3 py-2">Date</th><th className="px-3 py-2">Balance</th><th className="px-3 py-2">Source</th>
              </tr></thead>
              <tbody>{(balanceOverrides || []).map((o) => (
                <tr key={o.id} className="border-t">
                  <td className="px-3 py-1">{o.effective_date}</td>
                  <td className="px-3 py-1"><Money value={o.balance} /></td>
                  <td className="px-3 py-1 text-neutral-500">{o.source || "—"}</td>
                </tr>
              ))}</tbody>
            </table>
            <form onSubmit={overrideForm.handleSubmit(async (data) => { await recordOverride.mutateAsync(data); overrideForm.reset(); })}
              className="rounded border bg-white p-4">
              <h4 className="mb-3 text-sm font-semibold">Record Lender Balance</h4>
              <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
                <div>
                  <label className="block text-sm font-medium">Balance (₹)</label>
                  <input {...overrideForm.register("balance")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
                </div>
                <div>
                  <label className="block text-sm font-medium">Effective Date</label>
                  <input type="date" {...overrideForm.register("effective_date")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
                </div>
                <div>
                  <label className="block text-sm font-medium">Source</label>
                  <input {...overrideForm.register("source")} placeholder="e.g. lender statement Nov 2026" className="mt-1 w-full rounded border px-2 py-1 text-sm" />
                </div>
              </div>
              <button type="submit" disabled={recordOverride.isPending} className="mt-3 rounded bg-primary px-4 py-1.5 text-sm text-white disabled:opacity-50">
                {recordOverride.isPending ? "Saving..." : "Record Override"}
              </button>
            </form>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={!!reverseId}
        message="Reverse this payment? The account balance will be restored."
        onConfirm={async () => { await reversePay.mutateAsync(reverseId); setReverseId(null); }}
        onCancel={() => setReverseId(null)}
      />
      <ConfirmDialog
        open={!!reversePrepayId}
        message="Reverse this prepayment? The account balance will be restored."
        onConfirm={async () => { await reversePrepay.mutateAsync(reversePrepayId); setReversePrepayId(null); }}
        onCancel={() => setReversePrepayId(null)}
      />
    </div>
  );
}
