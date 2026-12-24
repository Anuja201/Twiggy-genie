import { cn, statusLabel } from "@/lib/format";
import type { OrderStatus } from "@/types/api";

export function StatusBadge({ status }: { status: OrderStatus }) {
  const tone =
    status === "DELIVERED"
      ? "bg-leaf-soft text-leaf"
      : status === "CANCELLED"
        ? "bg-chili-soft text-chili-dark"
        : "bg-saffron-soft text-saffron-dark";
  return <span className={cn("inline-flex items-center gap-1.5 rounded-full border border-current/10 px-3 py-1 text-xs font-bold", tone)}><span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-current" />{statusLabel(status)}</span>;
}
