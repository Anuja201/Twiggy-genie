"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, BellRing, MessageCircle, Plug, ShieldCheck, ShoppingBag, Sparkles, Wallet } from "lucide-react";
import { Logo } from "@/components/ui/Logo";
import { buttonClass } from "@/components/ui/Button";
import { useAuth } from "@/lib/auth";

const STEPS = [
  { icon: MessageCircle, title: "Ask in plain words", body: "\"Spicy veg dinner under 400 rupees, no peanuts.\" The genie understands diet, allergens, budget and city." },
  { icon: ShoppingBag, title: "Watch the cart build", body: "Dishes land in a live cart with every charge itemised. Change quantities any time." },
  { icon: ShieldCheck, title: "Confirm explicitly", body: "You get a full preview with an expiry. Nothing is ordered until you press confirm." },
  { icon: BellRing, title: "Track it live", body: "Follow your order from placed to delivered, with an honest estimated arrival time." },
];

const FEATURES = [
  { icon: Wallet, title: "Budget aware", body: "Set a budget and see instantly whether your total fits." },
  { icon: ShieldCheck, title: "Allergen safe", body: "Dishes that clash with your allergens are filtered out, not just flagged." },
  { icon: Sparkles, title: "No surprises", body: "Delivery, taxes and fees are shown before you commit." },
];

export default function LandingPage() {
  const { status } = useAuth();
  const authed = status === "authed";
  return (
    <div>
      <header className="mx-auto flex max-w-6xl items-center justify-between px-4 py-5">
        <Logo />
        <nav aria-label="Account" className="flex items-center gap-2">
          {authed ? (
            <Link href="/genie" className={buttonClass("primary", "md")}>
              Open the genie
            </Link>
          ) : (
            <>
              <Link href="/login" className={buttonClass("ghost", "md")}>
                Log in
              </Link>
              <Link href="/signup" className={buttonClass("primary", "md")}>
                Sign up
              </Link>
            </>
          )}
        </nav>
      </header>

      <main>
        <section className="mx-auto grid max-w-6xl items-center gap-10 px-4 pb-16 pt-8 lg:grid-cols-[1.1fr_0.9fr] lg:pt-16">
          <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }}>
            <p className="mb-4 inline-flex items-center gap-2 rounded-full bg-saffron-soft px-3 py-1 text-xs font-semibold text-saffron-dark">
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" /> Conversational food ordering
            </p>
            <h1 className="font-display text-5xl font-semibold leading-[1.05] tracking-tight sm:text-6xl">
              Wish for dinner.
              <br />
              <span className="text-chili">The genie</span> handles the rest.
            </h1>
            <p className="mt-5 max-w-xl text-lg text-ink-soft">
              Tell Twiggy Genie what you feel like eating. It finds restaurants that fit your diet and budget, builds your cart, and
              only orders after you confirm the price.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href={authed ? "/genie" : "/signup"} className={buttonClass("primary", "lg")}>
                {authed ? "Open the genie" : "Get started free"}
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <a href="#how" className={buttonClass("secondary", "lg")}>
                How it works
              </a>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, scale: 0.96 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5, delay: 0.15 }}
            className="card p-5"
            aria-hidden="true"
          >
            <div className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-md bg-chili px-4 py-2.5 text-sm text-white">
              Veg dinner for two under 700, not too spicy
            </div>
            <div className="mt-3 space-y-2 text-sm">
              <p className="rounded-lg bg-cream px-3 py-1.5 text-ink-soft">Searching restaurants... Calling search_restaurants</p>
              <p className="rounded-lg bg-cream px-3 py-1.5 text-ink-soft">Adding to cart... Calling add_to_cart</p>
            </div>
            <div className="mt-3 rounded-2xl rounded-bl-md border border-line bg-cream px-4 py-3 text-sm">
              Paneer butter masala and 4 butter naan from Saffron Table. That is 640 rupees with charges, within budget.
            </div>
            <div className="mt-3 flex items-center justify-between rounded-xl border border-saffron/60 bg-saffron-soft px-4 py-3 text-sm">
              <span className="font-semibold">Order preview ready</span>
              <span className="font-semibold text-chili-dark">Review and confirm</span>
            </div>
          </motion.div>
        </section>

        <section id="how" className="mx-auto max-w-6xl px-4 py-14">
          <h2 className="font-display text-3xl font-semibold">How it works</h2>
          <ol className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((s, i) => (
              <motion.li
                key={s.title}
                initial={{ opacity: 0, y: 14 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.07 }}
                className="card p-5"
              >
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-saffron-soft text-saffron-dark">
                  <s.icon className="h-5 w-5" aria-hidden="true" />
                </span>
                <h3 className="mt-4 font-display text-lg font-semibold">
                  {i + 1}. {s.title}
                </h3>
                <p className="mt-1.5 text-sm text-ink-soft">{s.body}</p>
              </motion.li>
            ))}
          </ol>
        </section>

        <section className="mx-auto max-w-6xl px-4 py-10">
          <div className="grid gap-4 md:grid-cols-3">
            {FEATURES.map((f) => (
              <div key={f.title} className="flex gap-3 rounded-2xl border border-line bg-paper/70 p-5">
                <f.icon className="mt-0.5 h-5 w-5 shrink-0 text-chili" aria-hidden="true" />
                <div>
                  <h3 className="font-semibold">{f.title}</h3>
                  <p className="mt-1 text-sm text-ink-soft">{f.body}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-4 py-14">
          <div className="overflow-hidden rounded-3xl bg-ink p-8 text-cream sm:p-12">
            <p className="inline-flex items-center gap-2 text-sm font-semibold text-saffron">
              <Plug className="h-4 w-4" aria-hidden="true" /> Model Context Protocol
            </p>
            <h2 className="mt-3 max-w-2xl font-display text-3xl font-semibold sm:text-4xl">Order from any AI assistant over MCP</h2>
            <p className="mt-3 max-w-2xl text-cream/75">
              Twiggy Genie exposes the same search, cart and order tools through an MCP server. Connect your favourite MCP-capable
              assistant and ask it to order. The same safety rules apply: allergen filtering, budget checks, an expiring preview and an
              explicit confirmation before anything is placed.
            </p>
            <ul className="mt-6 flex flex-wrap gap-2 text-sm">
              {["search_restaurants", "get_menu", "add_to_cart", "preview_order", "place_order", "track_order"].map((t) => (
                <li key={t} className="rounded-full border border-cream/20 bg-cream/10 px-3 py-1 font-mono text-xs">
                  {t}
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-4 pb-20 pt-6 text-center">
          <h2 className="font-display text-3xl font-semibold">Hungry yet?</h2>
          <p className="mx-auto mt-2 max-w-md text-ink-soft">Create an account in a minute and make your first wish.</p>
          <Link href={authed ? "/genie" : "/signup"} className={buttonClass("primary", "lg", "mt-6")}>
            {authed ? "Open the genie" : "Create your account"}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </section>
      </main>

      <footer className="border-t border-line py-6 text-center text-xs text-ink-soft">
        Twiggy Genie. Delivery times shown are estimates.
      </footer>
    </div>
  );
}
