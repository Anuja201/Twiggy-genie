import Link from "next/link";
import { ChevronRight } from "lucide-react";
import { StatusBadge } from "@/components/orders/StatusBadge";
import { formatDateTime, inr } from "@/lib/format";
import type { OrderView } from "@/types/api";

export function OrderCard({ order }: { order: OrderView }) {
  const count = order.items.reduce((n, i) => n + i.quantity, 0);
  return (
    <Link
      href={`/orders/${encodeURIComponent(order.id)}`}
      className="card flex items-center gap-4 p-4 transition-colors hover:bg-saffron-soft/50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-chili"
    >
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="truncate font-display text-lg font-semibold">{order.restaurant.name}</h3>
          <StatusBadge status={order.status} />
        </div>
        <p className="mt-0.5 truncate text-sm text-ink-soft">
          {order.items.map((i) => `${i.quantity} x ${i.name}`).join(", ")}
        </p>
        <p className="mt-1 text-xs text-ink-soft">
          Placed {formatDateTime(order.placed_at)}, {count} {count === 1 ? "item" : "items"}
        </p>
      </div>
      <p className="font-semibold tabular-nums">{inr(order.total)}</p>
      <ChevronRight className="h-5 w-5 text-ink-soft" aria-hidden="true" />
    </Link>
  );
}
