"use client";

import Link from "next/link";
import { ShoppingBag } from "lucide-react";
import { CartItemRow } from "@/components/cart/CartItemRow";
import { CartStatus } from "@/components/cart/CartStatus";
import { PriceBreakdown } from "@/components/cart/PriceBreakdown";
import { PageShell } from "@/components/ui/AppHeader";
import { AuthGuard } from "@/components/ui/AuthGuard";
import { buttonClass } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { SkeletonList } from "@/components/ui/Skeleton";
import { useCart } from "@/hooks/useCart";

function CartContent() {
  const { cart, loading, error, busyId, refetch, setQuantity, removeItem } = useCart();
  const empty = !cart || cart.items.length === 0;
  const blocked = !!cart && cart.issues.length > 0;

  return (
    <PageShell title="Your cart" subtitle={cart?.restaurant ? `From ${cart.restaurant.name}` : undefined}>
      {loading && !cart ? (
        <SkeletonList rows={3} />
      ) : error && !cart ? (
        <ErrorBanner
          action={
            <button type="button" className="font-semibold underline" onClick={() => void refetch()}>
              Try again
            </button>
          }
        >
          {error}
        </ErrorBanner>
      ) : empty ? (
        <div className="card">
          <EmptyState
            icon={<ShoppingBag className="h-6 w-6" aria-hidden="true" />}
            title="Your cart is empty"
            description="Ask the genie for something delicious and it will add dishes here."
            action={
              <Link href="/genie" className={buttonClass("primary", "md")}>
                Talk to the genie
              </Link>
            }
          />
        </div>
      ) : (
        <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_21rem] lg:items-start">
          <section className="card p-4 sm:p-5" aria-label="Cart items">
            <div className="mb-2 flex items-center justify-between border-b border-line pb-3"><div><p className="text-[10px] font-bold uppercase tracking-[0.16em] text-chili-dark">From one restaurant</p><h2 className="mt-1 font-display text-lg font-semibold">{cart.restaurant?.name ?? "Your selected dishes"}</h2></div><ShoppingBag className="h-5 w-5 text-chili" aria-hidden="true" /></div>
            <ul className="divide-y divide-line">
            {cart.items.map((it) => (
              <CartItemRow
                key={it.dish_id}
                item={it}
                busy={busyId === it.dish_id}
                onQuantity={(id, q) => void setQuantity(id, Math.max(0, q))}
                onRemove={(id) => void removeItem(id)}
              />
            ))}
            </ul>
          </section>
          <aside className="card h-fit space-y-4 p-5 lg:sticky lg:top-28" aria-label="Order summary">
            <div><p className="text-[10px] font-bold uppercase tracking-[0.16em] text-chili-dark">Ready when you are</p><h2 className="mt-1 font-display text-xl font-semibold">Order summary</h2></div>
            <PriceBreakdown subtotal={cart.subtotal} charges={cart.charges} total={cart.total} />
            <CartStatus cart={cart} />
            <Link
              href="/checkout"
              aria-disabled={blocked}
              className={buttonClass("primary", "lg", `w-full ${blocked ? "pointer-events-none opacity-50" : ""}`)}
            >
              Preview order
            </Link>
          </aside>
        </div>
      )}
    </PageShell>
  );
}

export default function CartPage() {
  return (
    <AuthGuard>
      <CartContent />
    </AuthGuard>
  );
}
