"use client";

import { useCallback, useEffect, useRef } from "react";
import { Sparkles } from "lucide-react";
import { Composer } from "@/components/chat/Composer";
import { MessageBubble } from "@/components/chat/MessageBubble";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { SkeletonList } from "@/components/ui/Skeleton";
import type { CartApi } from "@/hooks/useCart";
import type { ChatApi } from "@/hooks/useChatStream";
import type { DishCard } from "@/types/api";

const SUGGESTIONS = [
  "Something spicy and vegetarian under 400 rupees",
  "Best-rated biryani near me",
  "Light dinner for two, no dairy",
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
    <div className="flex h-full min-h-0 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-6">
        <div className="mx-auto max-w-3xl space-y-6">
          {historyError && <ErrorBanner>{historyError}</ErrorBanner>}
          {loadingHistory ? (
            <SkeletonList rows={4} />
          ) : messages.length === 0 ? (
            <div className="py-10 text-center">
              <span className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-saffron-soft text-saffron-dark">
                <Sparkles className="h-6 w-6" aria-hidden="true" />
              </span>
              <h2 className="mt-4 font-display text-3xl font-semibold">
                {userName ? `What shall we eat, ${userName.split(" ")[0]}?` : "What shall we eat?"}
              </h2>
              <p className="mx-auto mt-2 max-w-md text-sm text-ink-soft">
                Describe a craving, a budget or a dietary need. The genie searches, fills your cart and shows a preview to confirm.
              </p>
              <div className="mx-auto mt-6 flex max-w-xl flex-wrap justify-center gap-2">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => void send(s)}
                    disabled={busy}
                    className="rounded-full border border-line bg-paper px-3.5 py-1.5 text-sm text-ink-soft transition-colors hover:border-saffron hover:text-ink disabled:opacity-50"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div role="log" aria-label="Conversation" className="space-y-6">
              {messages.map((m) => (
                <MessageBubble key={m.id} message={m} onAddDish={addDish} />
              ))}
            </div>
          )}
          <div ref={endRef} />
        </div>
      </div>
      <Composer busy={busy} onSend={(t) => void send(t)} onStop={stop} />
    </div>
  );
}
