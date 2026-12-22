import Link from "next/link";
import { ShoppingBag } from "lucide-react";
import { CartItemRow } from "@/components/cart/CartItemRow";
import { CartStatus } from "@/components/cart/CartStatus";
import { PriceBreakdown } from "@/components/cart/PriceBreakdown";
import { buttonClass } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import type { CartApi } from "@/hooks/useCart";

/** Live cart for the /genie dashboard (right panel or mobile drawer). Presentational; state lives in useCart. */
export function CartPanel({ cartApi }: { cartApi: CartApi }) {
  const { cart, loading, error, busyId, setQuantity, removeItem, refetch } = cartApi;
  const empty = !cart || cart.items.length === 0;

  return (
    <section aria-label="Your cart" className="flex h-full min-h-0 flex-col">
      <header className="border-b border-line px-5 py-4 pr-12 lg:pr-5">
        <h2 className="font-display text-lg font-semibold">Your cart</h2>
        {cart?.restaurant && <p className="text-sm text-ink-soft">from {cart.restaurant.name}</p>}
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto px-5 py-3">
        {loading && !cart ? (
          <div className="space-y-3 py-2">
            <Skeleton className="h-14" />
            <Skeleton className="h-14" />
            <Skeleton className="h-24" />
          </div>
        ) : error && !cart ? (
          <ErrorBanner
            action={
              <button type="button" onClick={() => void refetch()} className="font-semibold underline">
                Try again
              </button>
            }
          >
            {error}
          </ErrorBanner>
        ) : empty ? (
          <EmptyState
            icon={<ShoppingBag className="h-6 w-6" aria-hidden="true" />}
            title="Your cart is empty"
            description="Ask the genie for something to eat and it will add dishes here."
            className="py-10"
          />
        ) : (
          <>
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
            <div className="mt-3 space-y-4 pb-3">
              <PriceBreakdown subtotal={cart.subtotal} charges={cart.charges} total={cart.total} />
              <CartStatus cart={cart} />
            </div>
          </>
        )}
      </div>

      {!empty && cart && (
        <footer className="space-y-2 border-t border-line p-4">
          <Link href="/checkout" className={buttonClass("primary", "lg", "w-full")}>
            Preview order
          </Link>
          <Link href="/cart" className={buttonClass("ghost", "sm", "w-full")}>
            Open full cart
          </Link>
        </footer>
      )}
    </section>
  );
}
