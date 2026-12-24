import { inr } from "@/lib/format";
import { FoodArtwork } from "@/components/ui/FoodArtwork";
import type { OrderLine } from "@/types/api";

export function OrderItems({ items }: { items: OrderLine[] }) {
  return (
    <ul className="divide-y divide-line text-sm">
      {items.map((it) => (
        <li key={it.dish_id} className="flex items-center justify-between gap-3 py-3">
          <span className="flex min-w-0 items-center gap-3">
            <FoodArtwork className="h-12 w-12 shrink-0 rounded-xl" />
            <span className="min-w-0"><span className="block line-clamp-2 font-medium leading-5 text-ink">{it.quantity} × {it.name}</span><span className="mt-0.5 block text-xs text-ink-soft">{inr(it.unit_price)} each</span></span>
          </span>
          <span className="font-medium tabular-nums">{inr(it.line_total)}</span>
        </li>
      ))}
    </ul>
  );
}
