"use client";

import Image from "next/image";
import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowUpRight, Check, Sparkles } from "lucide-react";
import type { ReactNode } from "react";
import { LampMark } from "@/components/ui/Logo";
import "./auth-redesign.css";

export function AuthShell({ title, subtitle, children, wide }: { title: string; subtitle: string; children: ReactNode; wide?: boolean }) {
  return (
    <div className="auth-experience">
      <aside className="auth-visual">
        <Image src="https://images.unsplash.com/photo-1551183053-bf91a1d81141?auto=format&fit=crop&w=1600&q=86" alt="A beautifully plated meal on a dinner table" fill priority unoptimized sizes="(max-width: 800px) 100vw, 42vw" className="auth-photo" />
        <div className="auth-photo-shade" />
        <Link href="/" className="auth-brand" aria-label="Twiggy Genie home"><LampMark className="auth-brand-icon" /><span>Twiggy <b>Genie</b></span></Link>
        <motion.div className="auth-story" initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .7, delay: .12 }}>
          <p className="auth-overline"><Sparkles size={13} /> A LITTLE MAGIC FOR YOUR APPETITE</p>
          <p className="auth-story-title">Good food<br />finds its way<br /><em>to you.</em></p>
          <p className="auth-story-copy">Tell Genie what you’re in the mood for. We’ll find the possibilities, and you stay in charge of every order.</p>
          <div className="auth-assurances"><span><Check size={14} /> Your preferences matter</span><span><Check size={14} /> You confirm before checkout</span></div>
        </motion.div>
        <div className="auth-photo-caption"><span>TWIGGY GENIE</span><span>GOOD TASTE, GOOD INSTINCTS <i>✳</i></span></div>
      </aside>
      <main className="auth-main">
        <div className="auth-mobile-brand"><Link href="/" className="auth-brand" aria-label="Twiggy Genie home"><LampMark className="auth-brand-icon" /><span>Twiggy <b>Genie</b></span></Link></div>
        <motion.section className={`auth-panel ${wide ? "auth-panel-wide" : ""}`} initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .55, ease: [0.22, 1, 0.36, 1] }}>
          <div className="auth-heading"><p className="auth-kicker">YOUR TABLE IS WAITING</p><h1>{title}</h1><p className="auth-subtitle">{subtitle}</p></div>
          <div className="auth-panel-content">{children}</div>
          <div className="auth-bottom-note"><span>Thoughtful food, one conversation at a time.</span><ArrowUpRight size={14} /></div>
        </motion.section>
      </main>
    </div>
  );
}
