import { AlertTriangle, Check, Clock } from "lucide-react";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { inr } from "@/lib/format";
import type { CartView } from "@/types/api";

/** Budget status, high-value warning, item issues, and the ETA estimate. */
export function CartStatus({ cart }: { cart: CartView }) {
  const { budget } = cart;
  const over = budget.limit !== null && !budget.within_budget;
  const overBy = budget.limit !== null ? Math.max(0, cart.total - budget.limit) : 0;
  return (
    <div className="space-y-3">
      {budget.limit !== null ? (
        <p
          className={`flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium ${
            over ? "bg-chili-soft text-chili-dark" : "bg-leaf-soft text-leaf"
          }`}
        >
          {over ? <AlertTriangle className="h-4 w-4" aria-hidden="true" /> : <Check className="h-4 w-4" aria-hidden="true" />}
          {over
            ? `Over your ${inr(budget.limit)} budget by ${inr(overBy)}`
            : `Within your ${inr(budget.limit)} budget${budget.remaining !== null ? `, ${inr(budget.remaining)} left` : ""}`}
        </p>
      ) : (
        <p className="text-xs text-ink-soft">No budget set. Add a default budget in your profile.</p>
      )}

      {cart.requires_high_value_ack && (
        <ErrorBanner tone="warning" title="High-value order">
          This total is above {inr(cart.high_value_threshold)}. You will need to acknowledge it at checkout.
        </ErrorBanner>
      )}

      {cart.issues.length > 0 && (
        <ErrorBanner title="Fix these before ordering">
          <ul className="list-disc pl-4">
            {cart.issues.map((i, n) => (
              <li key={`${i.dish_id}-${n}`}>{i.message}</li>
            ))}
          </ul>
        </ErrorBanner>
      )}

      {cart.eta_minutes !== null && (
        <p className="flex items-start gap-2 text-xs text-ink-soft">
          <Clock className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>
            Estimated delivery about {cart.eta_minutes} min. {cart.eta_note}
          </span>
        </p>
      )}
    </div>
  );
}
