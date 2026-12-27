"use client";

import { useEffect, useState, type CSSProperties, type PointerEvent } from "react";
import Link from "next/link";
import Image from "next/image";
import { motion, useReducedMotion, useScroll, useTransform } from "framer-motion";
import { ArrowDown, ArrowRight, ArrowUpRight, Check, Clock3, Menu, MessageCircle, Search, ShieldCheck, ShoppingBag, Sparkles, Star, X } from "lucide-react";
import { LampMark } from "@/components/ui/Logo";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";
import type { RestaurantCardData } from "@/types/api";

const FOOD = {
  hero: "https://images.unsplash.com/photo-1551183053-bf91a1d81141?auto=format&fit=crop&w=1800&q=88",
  pasta: "https://images.unsplash.com/photo-1473093295043-cdd812d0e601?auto=format&fit=crop&w=900&q=85",
  burger: "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=900&q=85",
  bowl: "https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=900&q=85",
};

const NAV_ITEMS = [{ label: "Home", href: "#top" }, { label: "Discover", href: "#discover" }, { label: "How it works", href: "#how" }, { label: "Our story", href: "#about" }];

const STEPS = [
  { icon: MessageCircle, number: "01", title: "Tell Genie what sounds good", body: "Share a craving, cuisine, budget or dietary preference in your own words." },
  { icon: ShoppingBag, number: "02", title: "Explore and build your cart", body: "Browse matching restaurants and dishes, then add your picks to a live cart." },
  { icon: ShieldCheck, number: "03", title: "Review before you order", body: "Check the address, items and full price. Your order is placed only after you confirm." },
];

const CATEGORIES = [
  { name: "Noodles & pasta", image: FOOD.pasta, className: "category-wide" },
  { name: "Stacked & savoury", image: FOOD.burger, className: "" },
  { name: "Fresh bowls", image: FOOD.bowl, className: "" },
];

function useSwarmCursor() {
  const [point, setPoint] = useState({ x: -200, y: -200 });
  const reduceMotion = useReducedMotion();
  useEffect(() => {
    if (reduceMotion || window.matchMedia("(pointer: coarse)").matches) return;
    let frame = 0;
    const move = (event: MouseEvent) => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => setPoint({ x: event.clientX, y: event.clientY }));
    };
    window.addEventListener("mousemove", move, { passive: true });
    return () => { cancelAnimationFrame(frame); window.removeEventListener("mousemove", move); };
  }, [reduceMotion]);
  if (reduceMotion) return null;
  return <div aria-hidden="true" className="swarm-pointer">{Array.from({ length: 7 }, (_, index) => <i key={index} style={{ left: point.x, top: point.y, "--particle-delay": `${index * 32}ms`, "--particle-size": `${5 - Math.min(index, 3) * 0.7}px` } as CSSProperties} />)}</div>;
}

function Reveal({ children, className = "", delay = 0 }: { children: React.ReactNode; className?: string; delay?: number }) {
  return <motion.div className={className} initial={{ opacity: 0, y: 26 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, amount: 0.18 }} transition={{ duration: 0.7, delay, ease: [0.22, 1, 0.36, 1] }}>{children}</motion.div>;
}

function TiltCard({ restaurant, index, href }: { restaurant: RestaurantCardData; index: number; href: string }) {
  const [tilt, setTilt] = useState({ x: 0, y: 0 });
  const onMove = (event: PointerEvent<HTMLElement>) => {
    if (event.pointerType !== "mouse") return;
    const box = event.currentTarget.getBoundingClientRect();
    setTilt({ x: (event.clientY - box.top - box.height / 2) / 24, y: (box.width / 2 - (event.clientX - box.left)) / 24 });
  };
  return (
    <motion.article className="restaurant-card" onPointerMove={onMove} onPointerLeave={() => setTilt({ x: 0, y: 0 })} style={{ transform: `perspective(900px) rotateX(${tilt.x}deg) rotateY(${tilt.y}deg)` }} whileHover={{ y: -5 }} transition={{ type: "spring", stiffness: 180, damping: 20 }}>
      <Link href={href} className="restaurant-card-link">
      <div className="restaurant-photo"><Image src={[FOOD.pasta, FOOD.bowl, FOOD.burger][index % 3]} alt="A freshly prepared meal" fill sizes="(max-width: 700px) 100vw, 33vw" unoptimized /><span className="photo-index">TG / 0{index + 1}</span><span className="rating-pill"><Star size={13} fill="currentColor" /> {restaurant.rating.toFixed(1)}</span></div>
      <div className="restaurant-meta"><div><h3>{restaurant.name}</h3><p>{restaurant.cuisine} <span>·</span> {restaurant.price_band}</p></div><ArrowUpRight size={19} /></div>
      <div className="restaurant-foot"><span><Clock3 size={14} /> {restaurant.eta_minutes ? `${restaurant.eta_minutes} min` : restaurant.eta_note}</span><span className={restaurant.is_open ? "open-label" : "closed-label"}>{restaurant.is_open ? "Open now" : "Closed"}</span></div>
      </Link>
    </motion.article>
  );
}

export default function LandingPage() {
  const { status } = useAuth();
  const [restaurants, setRestaurants] = useState<RestaurantCardData[]>([]);
  const [menuOpen, setMenuOpen] = useState(false);
  const [activeNav, setActiveNav] = useState("Home");
  const startHref = status === "authed" ? "/genie" : "/signup";
  const { scrollYProgress } = useScroll();
  const heroScale = useTransform(scrollYProgress, [0, 0.22], [1, 1.12]);
  const heroY = useTransform(scrollYProgress, [0, 0.22], [0, 48]);

  useEffect(() => {
    let active = true;
    api.searchRestaurants({ limit: 3 }).then((data) => { if (active) setRestaurants(data.restaurants); }).catch(() => { if (active) setRestaurants([]); });
    return () => { active = false; };
  }, []);

  return (
    <div className="tg-home">
      <SwarmCursor />
      <header className="tg-nav">
        <Link href="/" className="brand-lockup" aria-label="Twiggy Genie home"><LampMark className="brand-mark" /><span>Twiggy <b>Genie</b></span></Link>
        <nav className={`nav-links ${menuOpen ? "nav-open" : ""}`} aria-label="Main navigation">
          {NAV_ITEMS.map((item) => <Link href={item.href} key={item.label} onClick={() => { setActiveNav(item.label); setMenuOpen(false); }}>{item.label}{activeNav === item.label && <motion.span layoutId="nav-glow" className="nav-glow" transition={{ type: "spring", stiffness: 330, damping: 28 }} />}</Link>)}
        </nav>
        <div className="nav-actions"><Link href="/login" className="nav-login">Log in</Link><Link href={startHref} className="tg-button tg-button-gold nav-cta">Meet your Genie <ArrowRight size={15} /></Link></div>
        <button className="mobile-menu" aria-label={menuOpen ? "Close navigation" : "Open navigation"} aria-expanded={menuOpen} onClick={() => setMenuOpen(!menuOpen)}>{menuOpen ? <X /> : <Menu />}</button>
      </header>

      <main id="top">
        <section className="hero-section">
          <div className="hero-copy">
            <motion.p className="eyebrow" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.12 }}><span className="eyebrow-star">✳</span> A little magic for your appetite</motion.p>
            <h1 className="hero-title"><span className="masked-line"><motion.span initial={{ y: "110%" }} animate={{ y: 0 }} transition={{ duration: 0.85, delay: 0.16, ease: [0.22, 1, 0.36, 1] }}>Cravings, meet</motion.span></span><span className="masked-line gold-line"><motion.span initial={{ y: "110%" }} animate={{ y: 0 }} transition={{ duration: 0.9, delay: 0.28, ease: [0.22, 1, 0.36, 1] }}>your <em>Genie.</em></motion.span></span></h1>
            <motion.p className="hero-description" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.58, duration: 0.65 }}>The right meal is closer than you think. Tell Genie what you’re in the mood for, and find a new favourite in a conversation.</motion.p>
            <motion.div className="hero-actions" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.72 }}><Link href={startHref} className="tg-button tg-button-gold">Tell Genie what you crave <ArrowRight size={17} /></Link><Link href="#discover" className="tg-button tg-button-quiet">Explore the menu <ArrowDown size={15} /></Link></motion.div>
            <div className="hero-proof"><span><Check size={14} /> Your preferences, remembered</span><span><Check size={14} /> You confirm every order</span></div>
          </div>
          <motion.div className="hero-visual" style={{ scale: heroScale, y: heroY }} initial={{ opacity: 0, x: 28 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.9, delay: 0.2 }}>
            <div className="hero-image-wrap"><Image className="hero-image" src={FOOD.hero} alt="A richly dressed pasta dish, ready to share" fill sizes="(max-width: 700px) 88vw, 45vw" priority unoptimized /><div className="hero-image-shade" /><span className="image-caption">A GOOD PLACE TO START <i>✳</i></span></div>
            <motion.div className="floating-note note-top" animate={{ y: [0, -7, 0] }} transition={{ duration: 4.4, repeat: Infinity, ease: "easeInOut" }}><span className="note-orbit"><Sparkles size={17} /></span><span><b>What sounds good?</b><small>Genie is listening</small></span></motion.div>
            <motion.div className="floating-note note-bottom" animate={{ y: [0, 6, 0] }} transition={{ duration: 5.2, repeat: Infinity, ease: "easeInOut" }}><span className="note-status" /><span><b>Made for your mood</b><small>From first thought to first bite</small></span></motion.div>
            <div className="hero-orbit orbit-one" /><div className="hero-orbit orbit-two" />
          </motion.div>
          <a href="#discover" className="hero-scroll"><span>Scroll to explore</span><span className="scroll-line" /></a>
          <span className="hero-side-note">GOOD TASTE, GOOD INSTINCTS&nbsp; · &nbsp;EST. TG</span>
        </section>

        <section className="intro-strip" id="about"><p>Good food starts with<br /><span>a good feeling.</span></p><div><span className="intro-rule" /><p>Some days you know exactly what you want. Some days you need a little inspiration. Twiggy Genie helps you turn that first craving into a meal worth looking forward to.</p></div><Sparkles className="intro-spark" /></section>

        <section className="discover-section" id="discover">
          <div className="section-heading"><Reveal><p className="section-kicker">FOLLOW THE FLAVOUR <span>✳</span></p><h2>Good things<br />are <em>cooking.</em></h2></Reveal><Reveal delay={0.12} className="section-aside"><p>Big comfort, fresh ideas, and the little cravings you didn’t know you had. Start anywhere.</p><Link href={startHref} className="text-link">Find your next favourite <ArrowRight size={15} /></Link></Reveal></div>
          <div className="category-grid">{CATEGORIES.map((item, index) => <Reveal key={item.name} delay={index * 0.09} className={`category-card ${item.className}`}><Link href={startHref} className="category-link"><Image src={item.image} alt={item.name} fill sizes="(max-width: 700px) 100vw, 33vw" unoptimized /><span className="category-shade" /><span className="category-number">0{index + 1} / CRAVING</span><span className="category-name">{item.name}<ArrowUpRight size={18} /></span></Link></Reveal>)}</div>
        </section>

        <section className="restaurant-section">
          <div className="restaurant-heading"><div><p className="section-kicker">A FEW GOOD PLACES <span>✳</span></p><h2>Worth getting<br /><em>hungry for.</em></h2></div><p>Real places from the Twiggy Genie catalog, ready to explore with your Genie.</p></div>
          {restaurants.length ? <div className="restaurant-grid">{restaurants.map((restaurant, index) => <TiltCard key={restaurant.id} restaurant={restaurant} index={index} href={startHref} />)}</div> : <div className="restaurant-empty"><span className="empty-spark"><Search size={18} /></span><p>There’s a whole menu of possibilities.</p><span>Tell Genie what you’re craving to discover what’s available near you.</span><Link href={startHref} className="text-link">Explore with Genie <ArrowRight size={15} /></Link></div>}
        </section>

        <section className="how-section" id="how"><div className="how-heading"><Reveal><p className="section-kicker">A BETTER KIND OF FOOD FINDER <span>✳</span></p><h2>From “hmm” to<br /><em>“that’s the one.”</em></h2></Reveal><Reveal delay={0.12}><p className="how-deck">No endless scrolling spiral. Just an easy conversation that gets you closer to the meal you actually want.</p></Reveal></div><div className="steps-list">{STEPS.map((step, index) => <Reveal key={step.number} delay={index * 0.09}><article className="step-row"><span className="step-number">{step.number}</span><span className="step-icon"><step.icon size={20} /></span><div className="step-copy"><h3>{step.title}</h3><p>{step.body}</p></div><ArrowUpRight className="step-arrow" size={20} /></article></Reveal>)}</div></section>

        <section className="final-cta"><div className="cta-glow" /><div className="cta-content"><span className="cta-spark">✳</span><p className="section-kicker">YOUR NEXT GREAT MEAL IS CALLING</p><h2>Shall we find<br />you <em>something good?</em></h2><Link href={startHref} className="tg-button tg-button-gold">Start a conversation <ArrowRight size={17} /></Link><p className="cta-footnote">No pressure. Just possibilities.</p></div><div className="cta-decoration">TG<span>✳</span></div></section>
      </main>

      <footer className="tg-footer"><Link href="/" className="brand-lockup"><LampMark className="brand-mark" /><span>Twiggy <b>Genie</b></span></Link><p>Good food finds its way.</p><nav aria-label="Footer navigation"><Link href="/genie">Genie</Link><Link href="/cart">Cart</Link><Link href="/orders">Orders</Link><Link href="/profile">Profile</Link></nav><span className="footer-copy">© Twiggy Genie</span></footer>
    </div>
  );
}

function SwarmCursor() { return <UseSwarm />; }
function UseSwarm() { return useSwarmCursor(); }
