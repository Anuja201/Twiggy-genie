"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, Clock, MapPin, Radio } from "lucide-react";
import { PriceBreakdown } from "@/components/cart/PriceBreakdown";
import { OrderItems } from "@/components/orders/OrderItems";
import { OrderStepper } from "@/components/orders/OrderStepper";
import { StatusBadge } from "@/components/orders/StatusBadge";
import { PageShell } from "@/components/ui/AppHeader";
import { AuthGuard } from "@/components/ui/AuthGuard";
import { Button } from "@/components/ui/Button";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { SkeletonList } from "@/components/ui/Skeleton";
import { useToast } from "@/components/ui/Toast";
import { useOrder } from "@/hooks/useOrder";
import { formatDateTime, statusLabel } from "@/lib/format";

function OrderDetail({ id }: { id: string }) {
  const { order, loading, error, mode, cancelling, cancel, reload } = useOrder(id);
  const toast = useToast();
  const [confirming, setConfirming] = useState(false);

  const doCancel = async () => {
    const res = await cancel();
    setConfirming(false);
    if (res.ok) toast.success("Order cancelled.");
    else toast.error(res.message ?? "Could not cancel this order.");
  };

  return (
    <PageShell title="Order details">
      <Link href="/orders" className="-mt-3 mb-4 inline-flex items-center gap-1 text-sm font-medium text-ink-soft hover:text-ink">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" /> All orders
      </Link>

      {loading && !order ? (
        <SkeletonList rows={3} />
      ) : !order ? (
        <ErrorBanner
          action={
            <button type="button" className="font-semibold underline" onClick={() => void reload()}>
              Try again
            </button>
          }
        >
          {error ?? "Order not found."}
        </ErrorBanner>
      ) : (
        <div className="space-y-6">
          <section className="card overflow-hidden p-5 sm:p-6" aria-label="Order status">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="font-display text-2xl font-semibold">{order.restaurant.name}</h2>
                <p className="text-sm text-ink-soft">Placed {formatDateTime(order.placed_at)}</p>
              </div>
              <div className="flex flex-col items-end gap-1.5">
                <StatusBadge status={order.status} />
                {mode !== "ended" && (
                  <span className="inline-flex items-center gap-1 text-xs text-ink-soft">
                    <Radio className="h-3 w-3" aria-hidden="true" />
                    {mode === "live" ? "Live updates" : mode === "polling" ? "Refreshing every 5 seconds" : "Connecting..."}
                  </span>
                )}
              </div>
            </div>
            <p className="sr-only" role="status" aria-live="polite">
              Order status: {statusLabel(order.status)}
            </p>
            <div className="mt-5">
              <OrderStepper order={order} />
            </div>
            {error && (
              <ErrorBanner tone="warning" className="mt-4">
                Could not refresh: {error}
              </ErrorBanner>
            )}
            {order.status !== "DELIVERED" && order.status !== "CANCELLED" && (
              <p className="mt-4 flex items-start gap-2 text-sm text-ink-soft">
                <Clock className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                <span>
                  <strong className="text-ink">Estimated</strong> arrival in about {order.eta_minutes} min. {order.eta_note}
                </span>
              </p>
            )}
          </section>

          <div className="grid gap-6 md:grid-cols-2">
            <section className="card p-5 sm:p-6" aria-label="Items">
              <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-chili-dark">Your selection</p><h3 className="mb-2 mt-1 font-display text-xl font-semibold">Items</h3>
              <OrderItems items={order.items} />
              <div className="mt-3">
                <PriceBreakdown subtotal={order.subtotal} charges={order.charges} total={order.total} />
              </div>
            </section>
            <div className="space-y-6">
              <section className="card p-5 sm:p-6" aria-label="Delivery address">
                <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-chili-dark">Drop-off</p><h3 className="mb-2 mt-1 font-display text-lg font-semibold">Delivering to</h3>
                <p className="flex items-start gap-2 text-sm text-ink-soft">
                  <MapPin className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>
                    <span className="font-medium text-ink">{order.delivery_address.label}</span>
                    <br />
                    {order.delivery_address.line1}, {order.delivery_address.city}
                  </span>
                </p>
              </section>
              <section className="card p-5 sm:p-6" aria-label="History">
                <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-chili-dark">Updates</p><h3 className="mb-2 mt-1 font-display text-lg font-semibold">Order history</h3>
                <ol className="space-y-2 text-sm">
                  {[...order.history].reverse().map((h, i) => (
                    <li key={`${h.to_status}-${h.changed_at}-${i}`} className="flex justify-between gap-3">
                      <span className="font-medium">{statusLabel(h.to_status)}</span>
                      <span className="text-ink-soft">{formatDateTime(h.changed_at)}</span>
                    </li>
                  ))}
                </ol>
              </section>
            </div>
          </div>

          {order.can_cancel && (
            <section className="card flex flex-wrap items-center justify-between gap-3 p-5" aria-label="Cancel order">
              {confirming ? (
                <>
                  <p className="text-sm font-medium">Cancel this order? This cannot be undone.</p>
                  <div className="flex gap-2">
                    <Button variant="ghost" onClick={() => setConfirming(false)} disabled={cancelling}>
                      Keep order
                    </Button>
                    <Button variant="danger" loading={cancelling} onClick={() => void doCancel()}>
                      Yes, cancel order
                    </Button>
                  </div>
                </>
              ) : (
                <>
                  <p className="text-sm text-ink-soft">This order can still be cancelled.</p>
                  <Button variant="danger" onClick={() => setConfirming(true)}>
                    Cancel order
                  </Button>
                </>
              )}
            </section>
          )}
        </div>
      )}
    </PageShell>
  );
}

export default function OrderPage() {
  const params = useParams<{ id: string }>();
  const id = params?.id;
  return <AuthGuard>{id ? <OrderDetail id={decodeURIComponent(id)} /> : null}</AuthGuard>;
}
