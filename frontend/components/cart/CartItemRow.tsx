import { motion } from "framer-motion";
import { inr } from "@/lib/format";
import { Minus, Plus, Trash2 } from "lucide-react";
import { VegMark } from "@/components/ui/VegMark";
import { FoodArtwork } from "@/components/ui/FoodArtwork";
import type { CartItem } from "@/types/api";

interface Props {
  item: CartItem;
  busy: boolean;
  onQuantity: (dishId: string, quantity: number) => void;
  onRemove: (dishId: string) => void;
}

const stepBtn =
  "flex h-7 w-7 items-center justify-center rounded-lg text-ink transition-colors hover:bg-saffron-soft focus-visible:outline focus-visible:outline-2 focus-visible:outline-chili disabled:opacity-40";

export function CartItemRow({ item, busy, onQuantity, onRemove }: Props) {
  return (
    <motion.li className="cart-item-row flex gap-3 py-4" layout initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, x: 28, height: 0, marginTop: 0, marginBottom: 0 }} transition={{ duration: .24 }}>
      <FoodArtwork className="cart-thumb h-16 w-16 shrink-0 rounded-xl" />
      <div className="min-w-0 flex-1">
        <p className="flex items-start gap-1.5 text-sm font-semibold leading-snug text-ink"><VegMark type={item.veg_type} className="mt-0.5 shrink-0" /><span className="line-clamp-2">{item.name}</span></p>
        <p className="text-xs text-ink-soft">{inr(item.unit_price)} each</p>
        <div className="mt-2 flex items-center gap-2">
          <div className="inline-flex items-center rounded-xl border border-line bg-cream" role="group" aria-label={`Quantity for ${item.name}`}>
            <button
              type="button"
              className={stepBtn}
              disabled={busy}
              onClick={() => item.quantity <= 1 ? onRemove(item.dish_id) : onQuantity(item.dish_id, item.quantity - 1)}
              aria-label={item.quantity <= 1 ? `Remove ${item.name}` : `Decrease quantity of ${item.name}`}
            >
              <Minus className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
            <span className="cart-quantity min-w-[1.75rem] text-center text-sm font-semibold tabular-nums" aria-live="polite">
              {item.quantity}
            </span>
            <button
              type="button"
              className={stepBtn}
              disabled={busy}
              onClick={() => onQuantity(item.dish_id, item.quantity + 1)}
              aria-label={`Increase quantity of ${item.name}`}
            >
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          </div>
          <button
            type="button"
            disabled={busy}
            onClick={() => onRemove(item.dish_id)}
            aria-label={`Remove ${item.name} from cart`}
            className="rounded-lg p-1.5 text-ink-soft transition-colors hover:bg-chili-soft hover:text-chili-dark focus-visible:outline focus-visible:outline-2 focus-visible:outline-chili disabled:opacity-40"
          >
            <Trash2 className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      </div>
      <p className="cart-line-total text-sm font-semibold tabular-nums text-ink">{inr(item.line_total)}</p>
    </motion.li>
  );
}
