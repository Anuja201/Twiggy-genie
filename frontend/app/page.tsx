"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowDown, ArrowRight, Check, Clock3, MapPin, MessageCircle, ShieldCheck, ShoppingBag, Sparkles } from "lucide-react";
import { FoodArtwork } from "@/components/ui/FoodArtwork";
import { Logo } from "@/components/ui/Logo";
import { buttonClass } from "@/components/ui/Button";
import { useAuth } from "@/lib/auth";

const STEPS = [
  { icon: MessageCircle, number: "01", title: "Tell Genie what sounds good", body: "Share a craving, cuisine, budget or dietary preference in your own words." },
  { icon: ShoppingBag, number: "02", title: "Explore and build your cart", body: "Browse matching restaurants and dishes, then add your picks to a live cart." },
  { icon: ShieldCheck, number: "03", title: "Review before you order", body: "Check the address, items and full price. Your order is placed only after you confirm." },
];

const PREFERENCES = [
  { icon: Sparkles, title: "A conversation that gets you", body: "Describe the meal you want and refine the results as you go." },
  { icon: ShieldCheck, title: "Your food preferences stay in view", body: "Your saved diet and allergens are used to filter restaurant and menu results." },
  { icon: Clock3, title: "Clear before checkout", body: "Review the itemized total and estimated delivery time before confirming." },
];

export default function LandingPage() {
  const { status } = useAuth();
  const authed = status === "authed";
  const startHref = authed ? "/genie" : "/signup";

  return (
    <div className="overflow-hidden">
      <header className="mx-auto flex max-w-7xl items-center justify-between px-5 py-5 sm:px-8">
        <Logo />
        <nav aria-label="Account" className="flex items-center gap-2 sm:gap-3">
          <Link href="#how" className="hidden rounded-full px-4 py-2 text-sm font-semibold text-ink-soft transition hover:bg-paper hover:text-ink sm:inline-flex">How it works</Link>
          {authed ? (
            <Link href="/genie" className={buttonClass("primary", "md")}>Open Genie <ArrowRight className="h-4 w-4" aria-hidden="true" /></Link>
          ) : (
            <>
              <Link href="/login" className={buttonClass("ghost", "md")}>Log in</Link>
              <Link href="/signup" className={buttonClass("primary", "md")}>Get started <ArrowRight className="h-4 w-4" aria-hidden="true" /></Link>
            </>
          )}
        </nav>
      </header>

      <main>
        <section className="mx-auto grid max-w-7xl items-center gap-10 px-5 pb-16 pt-8 sm:px-8 md:pb-24 lg:grid-cols-[0.9fr_1.1fr] lg:gap-14 lg:pt-12">
          <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.55 }} className="relative z-10">
            <p className="mb-5 inline-flex items-center gap-2 rounded-full border border-saffron/40 bg-saffron-soft/70 px-3.5 py-1.5 text-xs font-bold uppercase tracking-[0.13em] text-saffron-dark">
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" /> Your personal food genie
            </p>
            <h1 className="max-w-2xl font-display text-[2.9rem] font-semibold leading-[1.04] tracking-[-0.045em] sm:text-6xl xl:text-7xl">
              Your cravings.<br /><span className="text-chili">One conversation</span><br />away.
            </h1>
            <p className="mt-6 max-w-xl text-base leading-7 text-ink-soft sm:text-lg sm:leading-8">
              Discover restaurants, explore delicious food and order your favorites with a personal AI food assistant.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link href={startHref} className={buttonClass("primary", "lg", "shadow-pop")}>
                Start ordering <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <a href="#how" className={buttonClass("secondary", "lg")}>
                Explore how it works <ArrowDown className="h-4 w-4" aria-hidden="true" />
              </a>
            </div>
            <div className="mt-8 flex flex-wrap gap-x-5 gap-y-2 text-xs font-medium text-ink-soft">
              <span className="inline-flex items-center gap-1.5"><Check className="h-3.5 w-3.5 text-leaf" aria-hidden="true" /> Your preferences travel with you</span>
              <span className="inline-flex items-center gap-1.5"><Check className="h-3.5 w-3.5 text-leaf" aria-hidden="true" /> You confirm before an order is placed</span>
            </div>
          </motion.div>

          <motion.div initial={{ opacity: 0, scale: 0.97, y: 12 }} animate={{ opacity: 1, scale: 1, y: 0 }} transition={{ duration: 0.65, delay: 0.08 }} className="relative mx-auto w-full max-w-[650px]">
            <div aria-hidden="true" className="absolute -right-10 -top-8 h-44 w-44 rounded-full bg-saffron-soft/80 blur-3xl" />
            <div aria-hidden="true" className="absolute -bottom-10 -left-12 h-48 w-48 rounded-full bg-chili-soft/70 blur-3xl" />
            <div className="relative overflow-hidden rounded-[2rem] border border-white/80 bg-paper p-3 shadow-pop sm:p-4">
              <div className="relative aspect-[1.18] overflow-hidden rounded-[1.5rem]">
                <FoodArtwork className="h-full w-full" priority />
                <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-ink/70 via-ink/20 to-transparent p-5 pt-20 text-white sm:p-7 sm:pt-24">
                  <p className="text-xs font-semibold uppercase tracking-[0.18em] text-white/75">A little inspiration</p>
                  <p className="mt-1 font-display text-2xl font-semibold sm:text-3xl">Make room for something lovely.</p>
                </div>
                <div className="absolute left-4 top-4 flex items-center gap-2 rounded-full border border-white/70 bg-paper/90 px-3 py-2 text-xs font-semibold text-ink shadow-lift backdrop-blur sm:left-5 sm:top-5">
                  <span className="flex h-6 w-6 items-center justify-center rounded-full bg-chili text-white"><Sparkles className="h-3.5 w-3.5" aria-hidden="true" /></span>
                  Meet your food genie
                </div>
              </div>
              <div className="grid grid-cols-3 gap-2 px-1 pb-1 pt-3 sm:gap-3 sm:px-2 sm:pt-4">
                <div className="rounded-xl bg-cream px-2.5 py-2.5 sm:px-3"><p className="text-[10px] font-bold uppercase tracking-wider text-ink-soft">Discover</p><p className="mt-0.5 text-xs font-semibold sm:text-sm">Good food</p></div>
                <div className="rounded-xl bg-cream px-2.5 py-2.5 sm:px-3"><p className="text-[10px] font-bold uppercase tracking-wider text-ink-soft">Personalize</p><p className="mt-0.5 text-xs font-semibold sm:text-sm">Your way</p></div>
                <div className="rounded-xl bg-cream px-2.5 py-2.5 sm:px-3"><p className="text-[10px] font-bold uppercase tracking-wider text-ink-soft">Confirm</p><p className="mt-0.5 text-xs font-semibold sm:text-sm">With clarity</p></div>
              </div>
            </div>
          </motion.div>
        </section>

        <section id="how" className="scroll-mt-8 border-y border-line/70 bg-paper/60">
          <div className="mx-auto max-w-7xl px-5 py-16 sm:px-8 sm:py-20">
            <div className="max-w-xl">
              <p className="text-xs font-bold uppercase tracking-[0.16em] text-chili-dark">Simple by design</p>
              <h2 className="mt-3 font-display text-3xl font-semibold tracking-tight sm:text-4xl">From craving to checkout, naturally.</h2>
              <p className="mt-3 text-sm leading-6 text-ink-soft sm:text-base">Keep the conversation easy. Genie takes care of the details and brings you back in for the important decisions.</p>
            </div>
            <ol className="mt-9 grid gap-3 md:grid-cols-3">
              {STEPS.map((step) => (
                <li key={step.number} className="group rounded-2xl border border-line bg-white p-5 transition duration-200 hover:-translate-y-1 hover:shadow-lift sm:p-6">
                  <div className="flex items-center justify-between"><span className="font-mono text-xs font-semibold tracking-widest text-chili">{step.number}</span><span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-cream text-chili"><step.icon className="h-5 w-5" aria-hidden="true" /></span></div>
                  <h3 className="mt-5 font-display text-xl font-semibold">{step.title}</h3>
                  <p className="mt-2 text-sm leading-6 text-ink-soft">{step.body}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section className="mx-auto grid max-w-7xl gap-10 px-5 py-16 sm:px-8 sm:py-20 lg:grid-cols-[0.8fr_1.2fr] lg:items-center">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-chili-dark">Made around your table</p>
            <h2 className="mt-3 max-w-md font-display text-3xl font-semibold tracking-tight sm:text-4xl">A better way to decide what’s for dinner.</h2>
            <p className="mt-4 max-w-md text-sm leading-6 text-ink-soft sm:text-base">Start with the way you eat, the amount you want to spend, or simply what sounds delicious.</p>
            <Link href={startHref} className={buttonClass("primary", "md", "mt-6")}>Find your next meal <ArrowRight className="h-4 w-4" aria-hidden="true" /></Link>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            {PREFERENCES.map((feature) => (
              <article key={feature.title} className="rounded-2xl border border-line bg-paper p-5 sm:p-6">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-white text-chili shadow-lift"><feature.icon className="h-5 w-5" aria-hidden="true" /></span>
                <h3 className="mt-5 font-display text-lg font-semibold leading-snug">{feature.title}</h3>
                <p className="mt-2 text-sm leading-6 text-ink-soft">{feature.body}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="px-5 pb-16 sm:px-8 sm:pb-20">
          <div className="relative mx-auto max-w-7xl overflow-hidden rounded-[2rem] bg-ink px-6 py-10 text-cream sm:px-10 sm:py-14 lg:px-16">
            <div aria-hidden="true" className="absolute -right-16 -top-24 h-80 w-80 rounded-full border border-white/10" />
            <div aria-hidden="true" className="absolute -right-4 -top-12 h-56 w-56 rounded-full border border-white/10" />
            <div className="relative max-w-2xl">
              <p className="inline-flex items-center gap-2 text-xs font-bold uppercase tracking-[0.16em] text-saffron"><MapPin className="h-4 w-4" aria-hidden="true" /> Bring your appetite</p>
              <h2 className="mt-4 font-display text-3xl font-semibold leading-tight sm:text-4xl">Your next favorite meal starts with a wish.</h2>
              <p className="mt-3 max-w-xl text-sm leading-6 text-cream/70 sm:text-base">Tell Genie what you’re in the mood for. You stay in control from the first suggestion to the final confirmation.</p>
              <Link href={startHref} className={buttonClass("primary", "lg", "mt-7")}>Start ordering <ArrowRight className="h-4 w-4" aria-hidden="true" /></Link>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-line bg-paper/50">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 px-5 py-6 text-sm text-ink-soft sm:flex-row sm:items-center sm:justify-between sm:px-8">
          <Logo />
          <nav aria-label="Footer" className="flex flex-wrap gap-x-5 gap-y-2">
            <Link href="/genie" className="hover:text-chili-dark">Genie</Link><Link href="/cart" className="hover:text-chili-dark">Cart</Link><Link href="/orders" className="hover:text-chili-dark">Orders</Link><Link href="/profile" className="hover:text-chili-dark">Profile</Link>
          </nav>
          <p className="text-xs">Delivery times are estimates.</p>
        </div>
      </footer>
    </div>
  );
}
