import Link from "next/link";
import { motion } from "framer-motion";
import { PreviewCard } from "@/components/chat/PreviewCard";
import { ToolTrace } from "@/components/chat/ToolTrace";
import { OrderCard } from "@/components/orders/OrderCard";
import { DishCard } from "@/components/restaurants/DishCard";
import { RestaurantCard, RestaurantHeader } from "@/components/restaurants/RestaurantCard";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { LampMark } from "@/components/ui/Logo";
import type { ChatCard, ChatMessage } from "@/hooks/useChatStream";
import type { DishCard as DishCardData } from "@/types/api";

interface Props {
  message: ChatMessage;
  onAddDish: (dish: DishCardData) => Promise<void>;
}

function Card({ card, onAddDish }: { card: ChatCard; onAddDish: Props["onAddDish"] }) {
  switch (card.kind) {
    case "restaurants":
      return (
        <section className="restaurant-recommendations" aria-label="Restaurant recommendations">
          <header className="restaurant-recommendations-heading">
            <p>Genie recommendations</p>
            <h3>Restaurants picked for you</h3>
          </header>
          <div className="space-y-3">
            {card.restaurants.map((r) => (
              <RestaurantCard key={r.id} restaurant={r} onAddDish={onAddDish} />
            ))}
          </div>
        </section>
      );
    case "menu":
      return (
        <section className="card space-y-3 p-4" aria-label={`Menu of ${card.restaurant.name}`}>
          <RestaurantHeader r={card.restaurant} />
          <div className="space-y-2">
            {card.dishes.map((d) => (
              <DishCard key={d.id} dish={d} onAdd={onAddDish} compact />
            ))}
          </div>
        </section>
      );
    case "preview":
      return <PreviewCard preview={card.preview} />;
    case "order":
      return (
        <div>
          <p className="mb-1 text-xs font-medium text-ink-soft">
            Order updated.{" "}
            <Link href={`/orders/${encodeURIComponent(card.order.id)}`} className="font-semibold text-chili-dark underline">
              Track it
            </Link>
          </p>
          <OrderCard order={card.order} />
        </div>
      );
  }
}

export function MessageBubble({ message, onAddDish }: Props) {
  if (message.role === "user") {
    return (
      <motion.div className="chat-message chat-user-message flex justify-end" initial={{ opacity: 0, y: 10, scale: .985 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: 5 }} transition={{ duration: .22 }}>
        <p className="chat-user-bubble max-w-[88%] whitespace-pre-wrap break-words rounded-[1.35rem] rounded-br-md bg-chili px-4 py-3 text-sm leading-6 text-white shadow-lift sm:max-w-[78%]">
          {message.content}
        </p>
      </motion.div>
    );
  }

  const waiting = message.streaming && !message.content && message.tools.length === 0;
  return (
    <motion.div className="chat-message chat-assistant-message flex gap-2.5 sm:gap-3" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 5 }} transition={{ duration: .25 }}>
      <LampMark className="mt-0.5 h-8 w-8 shrink-0" />
      <div className="min-w-0 flex-1 space-y-3">
        <div>
          <p className="chat-speaker mb-1.5 flex items-center gap-2 text-[11px] font-semibold text-ink-soft"><span className="text-ink">Genie</span><span aria-hidden="true" className="h-1 w-1 rounded-full bg-line" />Food assistant</p>
          <ToolTrace steps={message.tools} />
          {(message.content || waiting) && (
            <div
              aria-live="polite"
              aria-busy={message.streaming || undefined}
              className="chat-assistant-bubble whitespace-pre-wrap break-words rounded-[1.35rem] rounded-tl-md border border-line bg-white px-4 py-3 text-sm leading-6 shadow-lift sm:px-5"
            >
              {waiting ? <span className="typing-dots" aria-hidden="true"><i /><i /><i /></span> : message.content}
              {message.streaming && (
                <span aria-hidden="true" className="ml-0.5 inline-block h-4 w-1.5 translate-y-0.5 animate-pulse bg-chili" />
              )}
              {waiting && <span className="sr-only">The genie is thinking</span>}
            </div>
          )}
        </div>
        {message.cards.map((c) => (
          <Card key={c.key} card={c} onAddDish={onAddDish} />
        ))}
        {message.error && <ErrorBanner>{message.error}</ErrorBanner>}
      </div>
    </motion.div>
  );
}
