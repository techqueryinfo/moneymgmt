"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import Money from "@/components/common/Money";
import PageHeader from "@/components/common/PageHeader";
import StatusBadge from "@/components/common/StatusBadge";
import DataTable from "@/components/common/DataTable";
import ConfirmDialog from "@/components/common/ConfirmDialog";
import { mfTransactionSchema, navSchema, sipSchema } from "@/features/mutual-funds/schemas";
import {
  useAddNav, useCreateSip, useFolio, useMFTransactions, useNavHistory,
  useRecordTransaction, useReverseTransaction, useSips, useUpdateSip,
} from "@/features/mutual-funds/hooks";
import { useAccounts } from "@/features/accounts/hooks";
import { useEnsureWorkspace } from "@/hooks/use-active-workspace";

const TXN_TYPES = ["purchase", "redemption", "switch_in", "switch_out", "dividend_reinvest", "dividend_payout"];
const FREQUENCIES = ["monthly", "quarterly"];

export default function FolioDetailPage() {
  const { id } = useParams();
  const { workspaceId } = useEnsureWorkspace();
  const { data: folio } = useFolio(workspaceId, id);
  const { data: txns } = useMFTransactions(workspaceId, id);
  const { data: navHistory } = useNavHistory(workspaceId, id);
  const { data: sips } = useSips(workspaceId, id);
  const { data: accounts } = useAccounts(workspaceId);
  const recordTxn = useRecordTransaction(workspaceId, id);
  const reverseTxn = useReverseTransaction(workspaceId, id);
  const addNavMut = useAddNav(workspaceId, id);
  const createSip = useCreateSip(workspaceId, id);
  const updateSip = useUpdateSip(workspaceId, id);

  const [tab, setTab] = useState("transactions");
  const [showTxnForm, setShowTxnForm] = useState(false);
  const [showNavForm, setShowNavForm] = useState(false);
  const [showSipForm, setShowSipForm] = useState(false);
  const [reverseId, setReverseId] = useState(null);

  const txnForm = useForm({ resolver: zodResolver(mfTransactionSchema) });
  const navForm = useForm({ resolver: zodResolver(navSchema) });
  const sipForm = useForm({ resolver: zodResolver(sipSchema) });

  const watchUnits = txnForm.watch("units");
  const watchNav = txnForm.watch("nav");
  const watchType = txnForm.watch("transaction_type");
  const noAccount = watchType === "dividend_reinvest";

  const onTxnSubmit = async (data) => {
    await recordTxn.mutateAsync(data);
    txnForm.reset();
    setShowTxnForm(false);
  };
  const onNavSubmit = async (data) => {
    await addNavMut.mutateAsync(data);
    navForm.reset();
    setShowNavForm(false);
  };
  const onSipSubmit = async (data) => {
    await createSip.mutateAsync(data);
    sipForm.reset();
    setShowSipForm(false);
  };

  if (!folio) return <div className="text-neutral-500">Loading...</div>;

  const txnCols = [
    { key: "transaction_date", header: "Date" },
    { key: "transaction_type", header: "Type", render: (r) => <span className="capitalize">{r.transaction_type.replace("_", " ")}</span> },
    { key: "units", header: "Units", render: (r) => parseFloat(r.units).toFixed(3) },
    { key: "nav", header: "NAV", render: (r) => `₹${parseFloat(r.nav).toFixed(2)}` },
    { key: "amount", header: "Amount", render: (r) => <Money value={r.amount} /> },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions", header: "",
      render: (r) => r.status === "recorded"
        ? <button onClick={() => setReverseId(r.id)} className="text-xs text-neutral-500 hover:text-negative">Reverse</button>
        : null,
    },
  ];

  const navCols = [
    { key: "nav_date", header: "Date" },
    { key: "nav", header: "NAV", render: (r) => `₹${parseFloat(r.nav).toFixed(4)}` },
  ];

  const sipCols = [
    { key: "amount", header: "Amount", render: (r) => <Money value={r.amount} /> },
    { key: "frequency", header: "Frequency" },
    { key: "start_date", header: "Start Date" },
    { key: "sip_date", header: "Day", render: (r) => r.sip_date || "—" },
    { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
    {
      key: "actions", header: "",
      render: (r) => r.status === "active"
        ? <button onClick={() => updateSip.mutate({ sid: r.id, status: "stopped" })} className="text-xs text-neutral-500 hover:text-negative">Stop</button>
        : null,
    },
  ];

  return (
    <div>
      <PageHeader title={folio.fund_name} />

      <div className="mb-6 grid grid-cols-2 gap-4 rounded border bg-white p-4 md:grid-cols-4">
        <div>
          <div className="text-xs text-neutral-500">Fund Type</div>
          <div className="font-semibold capitalize">{folio.fund_type}</div>
        </div>
        <div>
          <div className="text-xs text-neutral-500">Current Units</div>
          <div className="font-semibold">{folio.current_units ? parseFloat(folio.current_units).toFixed(3) : "—"}</div>
        </div>
        <div>
          <div className="text-xs text-neutral-500">Current Value</div>
          <div className="font-semibold">
            {folio.current_value ? <Money value={folio.current_value} /> : <span className="text-neutral-400 text-sm">No NAV</span>}
          </div>
        </div>
        <div>
          <div className="text-xs text-neutral-500">Status</div>
          <StatusBadge status={folio.status} />
        </div>
      </div>

      <div className="mb-4 flex gap-2 border-b">
        {["transactions", "nav", "sips"].map((t) => (
          <button key={t} onClick={() => setTab(t)}
            className={`px-4 py-2 text-sm capitalize ${tab === t ? "border-b-2 border-neutral-900 font-semibold" : "text-neutral-500"}`}>
            {t === "nav" ? "NAV History" : t.charAt(0).toUpperCase() + t.slice(1)}
          </button>
        ))}
      </div>

      {tab === "transactions" && (
        <div>
          <div className="mb-4 flex justify-end">
            <button onClick={() => setShowTxnForm((v) => !v)} className="rounded bg-neutral-900 px-3 py-1.5 text-sm text-white">
              {showTxnForm ? "Cancel" : "Record Transaction"}
            </button>
          </div>
          {showTxnForm && (
            <form onSubmit={txnForm.handleSubmit(onTxnSubmit)} className="mb-4 rounded border bg-white p-4 shadow-sm">
              <div className="grid grid-cols-2 gap-4 md:grid-cols-3">
                <div>
                  <label className="block text-sm font-medium">Date</label>
                  <input type="date" {...txnForm.register("transaction_date")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
                </div>
                <div>
                  <label className="block text-sm font-medium">Type</label>
                  <select {...txnForm.register("transaction_type")} className="mt-1 w-full rounded border px-2 py-1 text-sm">
                    <option value="">Select</option>
                    {TXN_TYPES.map((t) => <option key={t} value={t}>{t.replace(/_/g, " ")}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium">Units</label>
                  <input {...txnForm.register("units")} className="mt-1 w-full rounded border px-2 py-1 text-sm"
                    onChange={(e) => {
                      txnForm.setValue("units", e.target.value);
                      const n = parseFloat(e.target.value), nav = parseFloat(watchNav);
                      if (!isNaN(n) && !isNaN(nav)) txnForm.setValue("amount", (n * nav).toFixed(2));
                    }} />
                </div>
                <div>
                  <label className="block text-sm font-medium">NAV (₹)</label>
                  <input {...txnForm.register("nav")} className="mt-1 w-full rounded border px-2 py-1 text-sm"
                    onChange={(e) => {
                      txnForm.setValue("nav", e.target.value);
                      const nav = parseFloat(e.target.value), u = parseFloat(watchUnits);
                      if (!isNaN(nav) && !isNaN(u)) txnForm.setValue("amount", (u * nav).toFixed(2));
                    }} />
                </div>
                <div>
                  <label className="block text-sm font-medium">Amount (₹)</label>
                  <input {...txnForm.register("amount")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
                </div>
                {!noAccount && (
                  <div>
                    <label className="block text-sm font-medium">Account</label>
                    <select {...txnForm.register("account_id")} className="mt-1 w-full rounded border px-2 py-1 text-sm">
                      <option value="">Select account</option>
                      {(accounts || []).map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
                    </select>
                  </div>
                )}
              </div>
              <button type="submit" disabled={recordTxn.isPending} className="mt-4 rounded bg-neutral-900 px-4 py-2 text-sm text-white disabled:opacity-50">
                {recordTxn.isPending ? "Saving..." : "Save"}
              </button>
            </form>
          )}
          {txns?.length === 0 ? (
            <p className="text-neutral-400 text-sm">No transactions yet.</p>
          ) : (
            <DataTable columns={txnCols} rows={txns || []} />
          )}
        </div>
      )}

      {tab === "nav" && (
        <div>
          <div className="mb-4 flex justify-end">
            <button onClick={() => setShowNavForm((v) => !v)} className="rounded bg-neutral-900 px-3 py-1.5 text-sm text-white">
              {showNavForm ? "Cancel" : "Add NAV"}
            </button>
          </div>
          {showNavForm && (
            <form onSubmit={navForm.handleSubmit(onNavSubmit)} className="mb-4 flex flex-wrap items-start gap-3 rounded border bg-white p-4">
              <div>
                <label className="block text-sm font-medium">Date</label>
                <input type="date" {...navForm.register("nav_date")} className="mt-1 rounded border px-2 py-1 text-sm" />
              </div>
              <div>
                <label className="block text-sm font-medium">NAV (₹)</label>
                <input {...navForm.register("nav")} className="mt-1 rounded border px-2 py-1 text-sm" placeholder="e.g. 75.50" />
              </div>
              <button type="submit" disabled={addNavMut.isPending} className="mt-6 rounded bg-neutral-900 px-4 py-2 text-sm text-white disabled:opacity-50">Save</button>
            </form>
          )}
          {navHistory?.length === 0 ? (
            <p className="text-neutral-400 text-sm">No NAV entries yet. Add NAV to see current value.</p>
          ) : (
            <DataTable columns={navCols} rows={navHistory || []} />
          )}
        </div>
      )}

      {tab === "sips" && (
        <div>
          <div className="mb-4 flex justify-end">
            <button onClick={() => setShowSipForm((v) => !v)} className="rounded bg-neutral-900 px-3 py-1.5 text-sm text-white">
              {showSipForm ? "Cancel" : "Add SIP"}
            </button>
          </div>
          {showSipForm && (
            <form onSubmit={sipForm.handleSubmit(onSipSubmit)} className="mb-4 rounded border bg-white p-4 shadow-sm">
              <div className="grid grid-cols-2 gap-4 md:grid-cols-3">
                <div>
                  <label className="block text-sm font-medium">Amount (₹)</label>
                  <input {...sipForm.register("amount")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
                  {sipForm.formState.errors.amount && <p className="text-xs text-red-600">{sipForm.formState.errors.amount.message}</p>}
                </div>
                <div>
                  <label className="block text-sm font-medium">Frequency</label>
                  <select {...sipForm.register("frequency")} className="mt-1 w-full rounded border px-2 py-1 text-sm">
                    <option value="">Select</option>
                    {FREQUENCIES.map((f) => <option key={f} value={f}>{f}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium">Start Date</label>
                  <input type="date" {...sipForm.register("start_date")} className="mt-1 w-full rounded border px-2 py-1 text-sm" />
                </div>
                <div>
                  <label className="block text-sm font-medium">SIP Day (1–31)</label>
                  <input type="number" {...sipForm.register("sip_date", { valueAsNumber: true })} className="mt-1 w-full rounded border px-2 py-1 text-sm" placeholder="optional" />
                </div>
                <div>
                  <label className="block text-sm font-medium">Account</label>
                  <select {...sipForm.register("account_id")} className="mt-1 w-full rounded border px-2 py-1 text-sm">
                    <option value="">Select account</option>
                    {(accounts || []).map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
                  </select>
                </div>
              </div>
              <button type="submit" disabled={createSip.isPending} className="mt-4 rounded bg-neutral-900 px-4 py-2 text-sm text-white disabled:opacity-50">Save SIP</button>
            </form>
          )}
          {sips?.length === 0 ? (
            <p className="text-neutral-400 text-sm">No SIPs yet.</p>
          ) : (
            <DataTable columns={sipCols} rows={sips || []} />
          )}
        </div>
      )}

      <ConfirmDialog
        open={!!reverseId}
        title="Reverse this transaction?"
        message="This will restore the account balance and undo the unit change."
        onCancel={() => setReverseId(null)}
        onConfirm={() => { reverseTxn.mutate(reverseId); setReverseId(null); }}
      />
    </div>
  );
}
