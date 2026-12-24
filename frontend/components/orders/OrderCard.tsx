import Link from "next/link";
import { ChevronRight, Store } from "lucide-react";
import { StatusBadge } from "@/components/orders/StatusBadge";
import { formatDateTime, inr } from "@/lib/format";
import type { OrderView } from "@/types/api";

export function OrderCard({ order }: { order: OrderView }) {
  const count = order.items.reduce((n, i) => n + i.quantity, 0);
  return (
    <Link
      href={`/orders/${encodeURIComponent(order.id)}`}
      className="group flex items-center gap-3 rounded-2xl border border-line bg-paper p-4 transition duration-200 hover:-translate-y-0.5 hover:border-saffron/80 hover:bg-white hover:shadow-lift focus-visible:outline focus-visible:outline-2 focus-visible:outline-chili sm:gap-4 sm:p-5"
    >
      <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-white text-chili shadow-sm sm:h-14 sm:w-14"><Store className="h-5 w-5" aria-hidden="true" /></span>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="truncate font-display text-lg font-semibold">{order.restaurant.name}</h3>
          <StatusBadge status={order.status} />
        </div>
        <p className="mt-1 line-clamp-2 text-sm leading-5 text-ink-soft">
          {order.items.map((i) => `${i.quantity} x ${i.name}`).join(", ")}
        </p>
        <p className="mt-1 text-xs text-ink-soft">
          Placed {formatDateTime(order.placed_at)}, {count} {count === 1 ? "item" : "items"}
        </p>
      </div>
      <p className="shrink-0 text-sm font-bold tabular-nums sm:text-base">{inr(order.total)}</p>
      <ChevronRight className="h-5 w-5 shrink-0 text-ink-soft transition group-hover:translate-x-0.5 group-hover:text-chili" aria-hidden="true" />
    </Link>
  );
}
