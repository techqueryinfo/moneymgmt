"use client";

export default function AmortizationTable({ data }) {
  if (!data) return null;

  return (
    <div className="space-y-4">
      {data.is_estimate && (
        <div className="rounded border border-yellow-300 bg-yellow-50 px-4 py-3 text-sm text-yellow-800">
          {data.warning}
        </div>
      )}
      {data.segments?.map((seg, si) => (
        <div key={si} className="rounded border">
          <div className="border-b bg-neutral-50 px-4 py-2 text-sm font-medium text-neutral-700">
            Rate: {seg.rate}% &mdash; From: {seg.from_date} &mdash; EMI: ₹
            {Number(seg.emi).toLocaleString("en-IN", { minimumFractionDigits: 2 })}
          </div>
          <table className="w-full text-sm">
            <thead className="bg-neutral-100">
              <tr>
                {["Month", "Opening", "EMI", "Principal", "Interest", "Closing"].map((h) => (
                  <th key={h} className="px-3 py-2 text-right first:text-left">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {seg.rows?.map((row, ri) => (
                <tr key={ri} className="border-t">
                  <td className="px-3 py-1">{row.month}</td>
                  <td className="px-3 py-1 text-right">
                    ₹{Number(row.opening_balance).toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                  </td>
                  <td className="px-3 py-1 text-right">
                    ₹{Number(row.emi).toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                  </td>
                  <td className="px-3 py-1 text-right">
                    ₹{Number(row.principal).toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                  </td>
                  <td className="px-3 py-1 text-right">
                    ₹{Number(row.interest).toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                  </td>
                  <td className="px-3 py-1 text-right">
                    ₹{Number(row.closing_balance).toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
    </div>
  );
}
