import { ShoppingBag, Soup, Sparkles } from "lucide-react";
import { cn } from "@/lib/format";

export function EmptyCartIllustration({ compact = false }: { compact?: boolean }) {
  return (
    <div className={cn("empty-cart-illustration", compact && "empty-cart-illustration-compact")} aria-hidden="true">
      <span className="empty-cart-orbit empty-cart-orbit-one" />
      <span className="empty-cart-orbit empty-cart-orbit-two" />
      <span className="empty-cart-bag">
        <ShoppingBag strokeWidth={1.35} />
        <span className="empty-cart-meal"><Soup strokeWidth={1.6} /></span>
      </span>
      <Sparkles className="empty-cart-spark empty-cart-spark-one" />
      <Sparkles className="empty-cart-spark empty-cart-spark-two" />
    </div>
  );
}
