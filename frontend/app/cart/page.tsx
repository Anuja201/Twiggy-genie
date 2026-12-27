"use client";

import Link from "next/link";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, ArrowUpRight, Check, Clock3, RefreshCw, ShoppingBag, Sparkles, Store } from "lucide-react";
import { CartItemRow } from "@/components/cart/CartItemRow";
import { CartStatus } from "@/components/cart/CartStatus";
import { PriceBreakdown } from "@/components/cart/PriceBreakdown";
import { AppHeader } from "@/components/ui/AppHeader";
import { AuthGuard } from "@/components/ui/AuthGuard";
import { buttonClass } from "@/components/ui/Button";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { SkeletonList } from "@/components/ui/Skeleton";
import { useCart } from "@/hooks/useCart";
import "./cart-redesign.css";

function CartContent() {
  const { cart, loading, error, busyId, refetch, setQuantity, removeItem } = useCart();
  const empty = !cart || cart.items.length === 0;
  const blocked = !!cart && cart.issues.length > 0;

  return (
    <div className="cart-experience">
      <AppHeader />
      <main className="cart-main">
        <motion.div className="cart-page-heading" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .45 }}>
          <div><p className="cart-kicker"><Sparkles size={13} /> A GOOD THING IS TAKING SHAPE</p><h1>Your Food<br className="cart-title-break" /> Selection<span>.</span></h1><p className="cart-heading-copy">Everything you’re looking forward to, gathered in one place.</p></div>
          {cart?.restaurant && <div className="cart-heading-restaurant"><span className="cart-heading-store"><Store size={17} /></span><span><small>SELECTED FROM</small><b>{cart.restaurant.name}</b></span><ArrowUpRight size={17} /></div>}
        </motion.div>

        {loading && !cart ? <section className="cart-loading"><SkeletonList rows={3} /></section> : error && !cart ? (
          <ErrorBanner className="cart-error" title="Your cart could not load" action={<button type="button" onClick={() => void refetch()} className="cart-retry"><RefreshCw size={14} /> Try again</button>}>{error}</ErrorBanner>
        ) : empty ? (
          <motion.section className="cart-empty" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
            <div className="cart-empty-art"><span className="empty-orbit empty-orbit-a" /><span className="empty-orbit empty-orbit-b" /><span className="empty-bag"><ShoppingBag size={45} strokeWidth={1.2} /></span><Sparkles className="empty-spark empty-spark-a" size={16} /><Sparkles className="empty-spark empty-spark-b" size={11} /></div>
            <p className="cart-empty-kicker">A blank page for a good meal</p><h2>Nothing on the table<br />just yet.</h2><p className="cart-empty-copy">Tell Genie what sounds good and we’ll build your selection together.</p>
            <Link href="/genie" className={buttonClass("primary", "lg", "cart-primary-button")}>Find something delicious <ArrowRight size={16} /></Link>
          </motion.section>
        ) : cart ? (
          <div className="cart-layout">
            <motion.section className="cart-items-panel" aria-label="Cart items" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .5, delay: .08 }}>
              <div className="cart-restaurant-banner"><span className="cart-store-icon"><Store size={18} /></span><div className="cart-restaurant-details"><span>YOUR RESTAURANT</span><h2>{cart.restaurant?.name ?? "Your selected dishes"}</h2></div><div className="cart-eta"><Clock3 size={15} /><span>{cart.eta_minutes !== null ? `About ${cart.eta_minutes} min` : "Delivery estimate"}</span></div></div>
              <ul className="cart-item-list"><AnimatePresence initial={false}>{cart.items.map((item) => <CartItemRow key={item.dish_id} item={item} busy={busyId === item.dish_id} onQuantity={(id, quantity) => void setQuantity(id, Math.max(1, quantity))} onRemove={(id) => void removeItem(id)} />)}</AnimatePresence></ul>
              <Link href="/genie" className="cart-continue"><span className="continue-plus">+</span> Add another dish <ArrowRight size={14} /></Link>
            </motion.section>

            <motion.aside className="cart-summary-panel" aria-label="Order total" initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .5, delay: .16 }}>
              <div className="summary-heading"><div><span>THE NUMBERS</span><h2>Order summary</h2></div><span className="summary-check"><Check size={15} /></span></div>
              <PriceBreakdown subtotal={cart.subtotal} charges={cart.charges} total={cart.total} />
              <div className="cart-status-wrap"><CartStatus cart={cart} /></div>
              <Link href="/checkout" aria-disabled={blocked} tabIndex={blocked ? -1 : undefined} onClick={(event) => { if (blocked) event.preventDefault(); }} className={buttonClass("primary", "lg", `cart-checkout-button ${blocked ? "cart-checkout-blocked" : ""}`)}>Continue to checkout <ArrowRight size={17} /></Link>
              <p className="cart-confirm-note"><Check size={13} /> You’ll review everything before placing your order.</p>
            </motion.aside>
          </div>
        ) : null}
      </main>
    </div>
  );
}

export default function CartPage() {
  return <AuthGuard><CartContent /></AuthGuard>;
}
