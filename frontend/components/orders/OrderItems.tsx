import { inr } from "@/lib/format";
import type { OrderLine } from "@/types/api";

export function OrderItems({ items }: { items: OrderLine[] }) {
  return (
    <ul className="divide-y divide-line text-sm">
      {items.map((it) => (
        <li key={it.dish_id} className="flex justify-between gap-3 py-2">
          <span className="min-w-0">
            <span className="font-medium text-ink">
              {it.quantity} x {it.name}
            </span>
            <span className="block text-xs text-ink-soft">{inr(it.unit_price)} each</span>
          </span>
          <span className="font-medium tabular-nums">{inr(it.line_total)}</span>
        </li>
      ))}
    </ul>
  );
}
