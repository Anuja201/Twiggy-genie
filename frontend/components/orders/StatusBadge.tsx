import { cn, statusLabel } from "@/lib/format";
import type { OrderStatus } from "@/types/api";

export function StatusBadge({ status }: { status: OrderStatus }) {
  const tone =
    status === "DELIVERED"
      ? "bg-leaf-soft text-leaf"
      : status === "CANCELLED"
        ? "bg-chili-soft text-chili-dark"
        : "bg-saffron-soft text-saffron-dark";
  return <span className={cn("rounded-full px-2.5 py-0.5 text-xs font-semibold", tone)}>{statusLabel(status)}</span>;
}
