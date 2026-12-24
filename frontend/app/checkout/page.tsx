"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Clock, MapPin, RefreshCw, ShieldCheck, Store } from "lucide-react";
import { PriceBreakdown } from "@/components/cart/PriceBreakdown";
import { OrderItems } from "@/components/orders/OrderItems";
import { PageShell } from "@/components/ui/AppHeader";
import { AuthGuard } from "@/components/ui/AuthGuard";
import { Button, buttonClass } from "@/components/ui/Button";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { SkeletonList } from "@/components/ui/Skeleton";
import { api, ApiError, getErrorMessage } from "@/lib/api";
import { inr } from "@/lib/format";
import type { OrderPreview } from "@/types/api";

function isConfirmationProblem(e: unknown): boolean {
  if (!(e instanceof ApiError)) return false;
  return e.status === 410 || /confirm|expire|preview/i.test(e.code);
}

function formatRemaining(ms: number): string {
  const s = Math.max(0, Math.ceil(ms / 1000));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

function CheckoutContent() {
  const router = useRouter();
  const [preview, setPreview] = useState<OrderPreview | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [placeError, setPlaceError] = useState<string | null>(null);
  const [needsRegen, setNeedsRegen] = useState(false);
  const [ack, setAck] = useState(false);
  const [placing, setPlacing] = useState(false);
  const [now, setNow] = useState(() => Date.now());
  const started = useRef(false);

  const generate = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    setPlaceError(null);
    setNeedsRegen(false);
    setAck(false);
    try {
      const p = await api.previewOrder();
      setPreview(p);
      setNow(Date.now());
    } catch (e) {
      setPreview(null);
      setLoadError(getErrorMessage(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (started.current) return; // avoid a duplicate preview under React strict mode
    started.current = true;
    void generate();
  }, [generate]);

  useEffect(() => {
    if (!preview) return;
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, [preview]);

  const expiresMs = preview ? new Date(preview.expires_at).getTime() - now : 0;
  const expired = !!preview && (Number.isNaN(expiresMs) || expiresMs <= 0);
  const mustAck = !!preview?.requires_high_value_ack;
  const canConfirm = !!preview && !expired && !needsRegen && !placing && (!mustAck || ack);

  const confirm = async () => {
    if (!preview || !canConfirm) return;
    setPlacing(true);
    setPlaceError(null);
    try {
      const order = await api.placeOrder(preview.confirmation_id, mustAck && ack ? true : undefined);
      router.replace(`/orders/${encodeURIComponent(order.id)}`);
    } catch (e) {
      if (isConfirmationProblem(e)) {
        setNeedsRegen(true);
        setPlaceError("This confirmation expired or is no longer valid. Generate a fresh preview to continue.");
      } else {
        setPlaceError(getErrorMessage(e));
      }
      setPlacing(false);
    }
  };

  return (
    <PageShell title="Review your order" subtitle="Nothing is ordered until you press confirm.">
      {loading ? (
        <SkeletonList rows={4} />
      ) : loadError || !preview ? (
        <ErrorBanner
          title="Could not prepare your order"
          action={
            <div className="flex gap-4">
              <button type="button" className="font-semibold underline" onClick={() => void generate()}>
                Try again
              </button>
              <Link href="/cart" className="font-semibold underline">
                Back to cart
              </Link>
            </div>
          }
        >
          {loadError ?? "Something went wrong."}
        </ErrorBanner>
      ) : (
        <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_23rem] lg:items-start">
          <section className="card p-5 sm:p-6" aria-label="Order summary">
            <div className="flex items-center gap-3 border-b border-line pb-4"><span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-cream text-chili"><Store className="h-5 w-5" aria-hidden="true" /></span><div><p className="text-[10px] font-bold uppercase tracking-[0.16em] text-chili-dark">Your order from</p><h2 className="mt-0.5 font-display text-xl font-semibold">{preview.restaurant.name}</h2></div></div>
            <div className="mt-3">
              <OrderItems items={preview.items} />
            </div>
            <div className="mt-4 space-y-2 border-t border-line pt-4 text-sm text-ink-soft">
              <p className="flex items-start gap-2">
                <MapPin className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                <span>
                  Delivering to <span className="font-medium text-ink">{preview.delivery_address.label}</span>:{" "}
                  {preview.delivery_address.line1}, {preview.delivery_address.city}
                </span>
              </p>
              <p className="flex items-start gap-2">
                <Clock className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                <span>
                  <strong className="text-ink">Estimate:</strong> about {preview.eta_minutes} min. This is an estimate, not a guarantee.{" "}
                  {preview.eta_note}
                </span>
              </p>
            </div>
          </section>

          <aside className="card h-fit space-y-4 border-saffron/50 p-5 sm:p-6 lg:sticky lg:top-28" aria-label="Confirm order">
            <div><p className="text-[10px] font-bold uppercase tracking-[0.16em] text-chili-dark">Final check</p><h2 className="mt-1 font-display text-xl font-semibold">Review and confirm</h2><p className="mt-1 text-xs leading-5 text-ink-soft">Your order is not placed until you choose the button below.</p></div>
            <PriceBreakdown subtotal={preview.subtotal} charges={preview.charges} total={preview.total} />

              <p
              className={`flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium ${
                expired || needsRegen ? "bg-chili-soft text-chili-dark" : "bg-saffron-soft text-saffron-dark"
              }`}
              role="timer"
              aria-live="off"
            >
              <Clock className="h-4 w-4" aria-hidden="true" />
              {expired || needsRegen ? "Preview expired" : `Price held for ${formatRemaining(expiresMs)}`}
            </p>

            {mustAck && (
              <label className="flex cursor-pointer items-start gap-2.5 rounded-xl border border-saffron/60 bg-saffron-soft/60 p-3 text-sm">
                <input
                  type="checkbox"
                  checked={ack}
                  onChange={(e) => setAck(e.target.checked)}
                  className="mt-0.5 h-4 w-4 accent-[#D3361D]"
                />
                <span>
                  I understand this is a high-value order of {inr(preview.total)} (above {inr(preview.high_value_threshold)}).
                </span>
              </label>
            )}

            {placeError && <ErrorBanner>{placeError}</ErrorBanner>}

            {expired || needsRegen ? (
              <Button size="lg" className="w-full" onClick={() => void generate()}>
                <RefreshCw className="h-4 w-4" aria-hidden="true" />
                Generate a new preview
              </Button>
            ) : (
              <Button size="lg" className="w-full" loading={placing} disabled={!canConfirm} onClick={() => void confirm()}>
                <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                Confirm and place order, {inr(preview.total)}
              </Button>
            )}
            <Link href="/cart" className={buttonClass("ghost", "sm", "w-full")}>
              Back to cart
            </Link>
          </aside>
        </div>
      )}
    </PageShell>
  );
}

export default function CheckoutPage() {
  return (
    <AuthGuard>
      <CheckoutContent />
    </AuthGuard>
  );
}
