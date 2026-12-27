"use client";

import { useCallback, useEffect, useRef } from "react";
import Image from "next/image";
import { AnimatePresence, motion } from "framer-motion";
import { Check, CircleHelp, Sparkles } from "lucide-react";
import { Composer } from "@/components/chat/Composer";
import { MessageBubble } from "@/components/chat/MessageBubble";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { SkeletonList } from "@/components/ui/Skeleton";
import { FoodArtwork } from "@/components/ui/FoodArtwork";
import "./chat-redesign.css";
import type { CartApi } from "@/hooks/useCart";
import type { ChatApi } from "@/hooks/useChatStream";
import type { DishCard } from "@/types/api";

const SUGGESTIONS = [
  "Find vegetarian food under 400 rupees",
  "Show me a spicy biryani",
  "Help me choose dinner",
  "What is in my cart?",
];

interface Props {
  chat: ChatApi;
  cartApi: CartApi;
  userName?: string;
}

export function ChatWindow({ chat, cartApi, userName }: Props) {
  const { messages, busy, loadingHistory, historyError, send, stop } = chat;
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  const addDish = useCallback(
    async (dish: DishCard) => {
      await cartApi.addItem(dish.id, 1);
    },
    [cartApi],
  );

  return (
    <div className="chat-window flex h-full min-h-0 flex-col">
      <header className="chat-topbar flex items-center justify-between border-b border-line/80 bg-cream/75 px-4 py-3 sm:px-6">
        <div className="flex min-w-0 items-center gap-3">
          <motion.span className="genie-avatar flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-chili text-white shadow-lift" animate={{ boxShadow: ["0 0 0 rgba(246,173,20,0)", "0 0 24px rgba(246,173,20,.25)", "0 0 0 rgba(246,173,20,0)"] }} transition={{ duration: 3.5, repeat: Infinity }}><Sparkles className="h-4 w-4" aria-hidden="true" /></motion.span>
          <div className="min-w-0"><h1 className="truncate font-display text-base font-semibold">Your food genie</h1><p className="text-[11px] text-ink-soft">A good meal starts with a conversation</p></div>
        </div>
        <span className="genie-ready hidden items-center gap-1.5 rounded-full border border-line bg-paper px-3 py-1.5 text-[11px] font-medium text-ink-soft sm:inline-flex"><span className="h-1.5 w-1.5 rounded-full bg-leaf" aria-hidden="true" /> Ready to help</span>
      </header>
      <div className="chat-scroll min-h-0 flex-1 overflow-y-auto px-4 py-6">
        <div className="mx-auto max-w-3xl space-y-6">
          {historyError && <ErrorBanner className="chat-error">{historyError}</ErrorBanner>}
          {loadingHistory ? (
            <SkeletonList rows={4} />
          ) : messages.length === 0 ? (
            <motion.div className="genie-welcome mx-auto grid max-w-3xl items-center gap-5 py-5 sm:py-8 md:grid-cols-[1fr_0.8fr] md:gap-8" initial={{ opacity: 0, y: 17 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .55 }}>
              <div>
                <span className="welcome-tag inline-flex items-center gap-2 rounded-full bg-saffron-soft px-3 py-1.5 text-xs font-semibold text-saffron-dark"><Sparkles className="h-3.5 w-3.5" aria-hidden="true" /> Your table, your way</span>
                <h2 className="mt-4 font-display text-3xl font-semibold leading-tight sm:text-4xl">
                  {userName ? `What sounds good, ${userName.split(" ")[0]}?` : "What sounds good today?"}
                </h2>
                <p className="mt-3 max-w-md text-sm leading-6 text-ink-soft">
                  Tell Genie what you’re craving, set a budget, or mention a dietary need. Explore a menu, fill your cart, then review before you confirm.
                </p>
                <div className="welcome-assurance mt-5 flex items-start gap-2 rounded-xl border border-leaf/20 bg-leaf-soft/50 p-3 text-xs leading-5 text-ink-soft">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-leaf" aria-hidden="true" />
                  <span>Your saved diet and allergens are applied to search. Orders always need your confirmation.</span>
                </div>
              </div>
              <div className="welcome-hero-visual relative aspect-[1.22] overflow-hidden rounded-3xl border border-line shadow-lift"><FoodArtwork className="h-full w-full" /><span className="welcome-mascot-badge" aria-hidden="true">&#x1F9D1;&#x200D;&#x1F373; <span>Genie kitchen</span></span><div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-ink/60 to-transparent px-4 pb-4 pt-12"><p className="text-xs font-semibold text-white/75">Let’s make dinner</p><p className="mt-0.5 font-display text-xl font-semibold text-white">One wish at a time.</p></div></div>
              <div className="md:col-span-2">
                <p className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-ink-soft"><CircleHelp className="h-3.5 w-3.5" aria-hidden="true" /> Try asking</p>
                <div className="flex max-w-3xl flex-wrap gap-2">
                {SUGGESTIONS.map((s) => (
                  <motion.button
                    key={s}
                    type="button"
                    onClick={() => void send(s)}
                    disabled={busy}
                    whileHover={{ y: -2 }} whileTap={{ scale: .98 }} className="suggestion-pill rounded-full border border-line bg-white px-3.5 py-2 text-left text-xs font-medium text-ink-soft shadow-sm transition duration-200 hover:-translate-y-0.5 hover:border-saffron hover:text-ink hover:shadow-lift disabled:opacity-50 sm:text-sm"
                  >
                    {s}
                  </motion.button>
                ))}
              </div>
              </div>
            </motion.div>
          ) : (
            <div role="log" aria-label="Conversation" className="chat-log space-y-6">
              <AnimatePresence initial={false}>
              {messages.map((m) => (
                <MessageBubble key={m.id} message={m} onAddDish={addDish} />
              ))}
              </AnimatePresence>
            </div>
          )}
          <div ref={endRef} />
        </div>
      </div>
      <Composer busy={busy} onSend={(t) => void send(t)} onStop={stop} />
    </div>
  );
}
