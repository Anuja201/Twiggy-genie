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
        <div className="grid gap-6 lg:grid-cols-[1fr_20rem]">
          <ul className="card divide-y divide-line px-5 py-2">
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
          <aside className="card h-fit space-y-4 p-5" aria-label="Order summary">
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
