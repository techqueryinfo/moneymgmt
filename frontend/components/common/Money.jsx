import { formatINR } from "@/lib/format";

export default function Money({ value, className = "" }) {
  return <span className={className}>{formatINR(value)}</span>;
}
