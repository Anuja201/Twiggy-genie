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
    <section aria-label="Your cart" className="chat-cart-panel flex h-full min-h-0 flex-col">
      <header className="border-b border-line px-5 py-4 pr-12 lg:pr-5">
        <div className="flex items-center justify-between gap-3"><div><p className="text-[10px] font-bold uppercase tracking-[0.16em] text-chili-dark">Your order</p><h2 className="font-display text-xl font-semibold">Your cart</h2></div><span className="flex h-10 w-10 items-center justify-center rounded-xl bg-cream text-chili"><ShoppingBag className="h-4 w-4" aria-hidden="true" /></span></div>
        {cart?.restaurant && <p className="mt-2 truncate rounded-lg bg-cream px-3 py-2 text-xs font-medium text-ink-soft">Items from <span className="font-semibold text-ink">{cart.restaurant.name}</span></p>}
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
            <div className="mt-4 space-y-4 rounded-2xl border border-line bg-white p-4 pb-4 shadow-sm">
              <PriceBreakdown subtotal={cart.subtotal} charges={cart.charges} total={cart.total} />
              <CartStatus cart={cart} />
            </div>
          </>
        )}
      </div>

      {!empty && cart && (
        <footer className="space-y-2 border-t border-line bg-paper/70 p-4">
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
