import Money from "@/components/common/Money";

export default function SummaryCard({ title, value, money = true, children }) {
  return (
    <div className="rounded border bg-white p-4">
      <p className="text-sm text-neutral-500">{title}</p>
      <p className="mt-1 text-xl font-semibold">{money ? <Money value={value} /> : value}</p>
      {children}
    </div>
  );
}
