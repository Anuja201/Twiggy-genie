import { Check, X } from "lucide-react";
import { ORDER_STEPS } from "@/lib/constants";
import { cn, formatTime, statusLabel } from "@/lib/format";
import type { OrderView } from "@/types/api";

export function OrderStepper({ order }: { order: OrderView }) {
  const cancelled = order.status === "CANCELLED";
  const currentIdx = ORDER_STEPS.indexOf(order.status);
  const timeFor = (s: string) => order.history.find((h) => h.to_status === s)?.changed_at;

  // When cancelled, show the steps that were reached before cancellation as done.
  const reached = (s: string) => order.history.some((h) => h.to_status === s);

  return (
    <div>
      {cancelled && (
        <p role="status" className="mb-4 flex items-center gap-2 rounded-xl bg-chili-soft px-3 py-2 text-sm font-semibold text-chili-dark">
          <X className="h-4 w-4" aria-hidden="true" />
          This order was cancelled{timeFor("CANCELLED") ? ` at ${formatTime(timeFor("CANCELLED") as string)}` : ""}.
        </p>
      )}
      <ol className="grid gap-3 rounded-2xl bg-cream/70 p-4 sm:grid-cols-5 sm:gap-2 sm:p-5" aria-label="Order progress">
        {ORDER_STEPS.map((step, i) => {
          const done = cancelled ? reached(step) : i < currentIdx || order.status === "DELIVERED";
          const current = !cancelled && i === currentIdx && order.status !== "DELIVERED";
          const at = timeFor(step);
          return (
            <li
              key={step}
              aria-current={current ? "step" : undefined}
              className="relative flex items-center gap-3 rounded-xl sm:flex-col sm:items-start sm:gap-2"
            >
              <div className="flex items-center sm:w-full">
                <span
                  className={cn(
                    "relative flex h-9 w-9 shrink-0 items-center justify-center rounded-full border-2 text-xs font-bold shadow-sm",
                    done && "border-leaf bg-leaf text-white",
                    current && "border-chili bg-chili text-white",
                    !done && !current && "border-line bg-paper text-ink-soft",
                  )}
                >
                  {done ? <Check className="h-4 w-4" aria-hidden="true" /> : i + 1}
                  {current && <span aria-hidden="true" className="absolute inset-0 animate-ping rounded-full bg-chili/40 motion-reduce:hidden" />}
                </span>
                {i < ORDER_STEPS.length - 1 && (
                  <span aria-hidden="true" className={cn("ml-2 hidden h-0.5 flex-1 sm:block", done ? "bg-leaf" : "bg-line")} />
                )}
              </div>
              <div>
                <p className={cn("text-sm font-semibold", !done && !current ? "text-ink-soft" : "text-ink")}>{statusLabel(step)}</p>
                <p className="text-xs text-ink-soft">{at ? formatTime(at) : done || current ? "" : "Pending"}</p>
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
