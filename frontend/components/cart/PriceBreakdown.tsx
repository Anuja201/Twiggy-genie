import { inr } from "@/lib/format";
import type { Charge } from "@/types/api";

interface Props {
  subtotal: number;
  charges: Charge[];
  total: number;
}

export function PriceBreakdown({ subtotal, charges, total }: Props) {
  return (
    <dl className="space-y-1.5 text-sm">
      <div className="flex justify-between">
        <dt className="text-ink-soft">Subtotal</dt>
        <dd className="tabular-nums">{inr(subtotal)}</dd>
      </div>
      {charges.map((c) => (
        <div key={c.code} className="flex justify-between">
          <dt className="text-ink-soft">{c.label}</dt>
          <dd className="tabular-nums">{inr(c.amount)}</dd>
        </div>
      ))}
      <div className="flex justify-between border-t border-dashed border-line pt-2 text-base font-semibold">
        <dt>Total</dt>
        <dd className="tabular-nums">{inr(total)}</dd>
      </div>
    </dl>
  );
}
