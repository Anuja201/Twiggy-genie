import Link from "next/link";
import { ArrowRight, Clock, MapPin } from "lucide-react";
import { PriceBreakdown } from "@/components/cart/PriceBreakdown";
import { OrderItems } from "@/components/orders/OrderItems";
import { buttonClass } from "@/components/ui/Button";
import type { OrderPreview } from "@/types/api";

/** Inline order preview. Confirming happens on /checkout, never from chat. */
export function PreviewCard({ preview }: { preview: OrderPreview }) {
  return (
    <section aria-label="Order preview" className="card border-saffron/60 p-4">
      <p className="text-xs font-semibold uppercase tracking-wide text-saffron-dark">Order preview, not placed yet</p>
      <h3 className="mt-1 font-display text-lg font-semibold">{preview.restaurant.name}</h3>
      <div className="mt-2">
        <OrderItems items={preview.items} />
      </div>
      <div className="mt-3">
        <PriceBreakdown subtotal={preview.subtotal} charges={preview.charges} total={preview.total} />
      </div>
      <div className="mt-3 space-y-1 text-xs text-ink-soft">
        <p className="flex items-start gap-1.5">
          <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          {preview.delivery_address.label}: {preview.delivery_address.line1}, {preview.delivery_address.city}
        </p>
        <p className="flex items-start gap-1.5">
          <Clock className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          Estimated delivery about {preview.eta_minutes} min. {preview.eta_note}
        </p>
      </div>
      <Link href="/checkout" className={buttonClass("primary", "md", "mt-4 w-full")}>
        Review and confirm
        <ArrowRight className="h-4 w-4" aria-hidden="true" />
      </Link>
    </section>
  );
}
