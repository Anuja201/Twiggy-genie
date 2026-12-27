"use client";

import { useState } from "react";
import { Clock, Flame, Plus, Star } from "lucide-react";
import { VegMark } from "@/components/ui/VegMark";
import { Button } from "@/components/ui/Button";
import { FoodArtwork } from "@/components/ui/FoodArtwork";
import { allergenLabel } from "@/lib/constants";
import { cn, inr } from "@/lib/format";
import type { DishCard as DishCardData } from "@/types/api";

interface Props {
  dish: DishCardData;
  onAdd?: (dish: DishCardData) => Promise<void> | void;
  compact?: boolean;
}

export function DishCard({ dish, onAdd, compact }: Props) {
  const [pending, setPending] = useState(false);

  const add = async () => {
    if (!onAdd) return;
    setPending(true);
    try {
      await onAdd(dish);
    } finally {
      setPending(false);
    }
  };

  return (
    <article
      className={cn(
        "dish-card flex min-w-0 gap-3 rounded-2xl border border-line bg-white p-3 transition duration-200 hover:border-saffron/70 hover:shadow-lift",
        !dish.is_available && "opacity-60",
        compact ? "items-start" : "items-stretch",
      )}
    >
      <FoodArtwork className="h-16 w-16 shrink-0 rounded-xl sm:h-[4.5rem] sm:w-[4.5rem]" />
      <div className="min-w-0 flex-1">
        <div className="flex items-start gap-2">
          <VegMark type={dish.veg_type} className="mt-1" />
          <h4 className="text-sm font-semibold leading-snug text-ink">{dish.name}</h4>
        </div>
        <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-soft">
          <span className="inline-flex items-center gap-1" title={`Spice level ${dish.spice_level} of 5`}>
            <Flame className={cn("h-3.5 w-3.5", dish.spice_level >= 3 ? "text-chili" : "text-saffron")} aria-hidden="true" />
            <span className="sr-only">Spice level </span>
            {dish.spice_level}/5
          </span>
          <span className="inline-flex items-center gap-1">
            <Star className="h-3.5 w-3.5 fill-saffron text-saffron" aria-hidden="true" />
            {dish.rating.toFixed(1)}
          </span>
          <span className="inline-flex items-center gap-1">
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            {dish.eta_minutes ?? dish.prep_minutes} min
          </span>
          {dish.jain_friendly && <span className="rounded-full bg-leaf-soft px-2 py-0.5 font-medium text-leaf">Jain friendly</span>}
        </div>
        <p className="mt-1.5 text-xs text-ink-soft">
          {dish.allergens === null
            ? "Allergen info not available"
            : dish.allergens.length === 0
              ? "No listed allergens"
              : `Contains ${dish.allergens.map(allergenLabel).join(", ")}`}
        </p>
      </div>
      <div className="flex shrink-0 flex-col items-end justify-between gap-2">
        <div className="text-right">
          <p className="text-sm font-semibold tabular-nums">{inr(dish.price)}</p>
          {dish.estimated_total_for_one !== null && (
            <p className="text-[11px] text-ink-soft">about {inr(dish.estimated_total_for_one)} with charges</p>
          )}
        </div>
        {onAdd &&
          (dish.is_available ? (
            <Button size="sm" variant="secondary" loading={pending} onClick={add} aria-label={`Add ${dish.name} to cart`}>
              {!pending && <Plus className="h-3.5 w-3.5" aria-hidden="true" />}
              Add
            </Button>
          ) : (
            <span className="text-xs font-medium text-ink-soft">Unavailable</span>
          ))}
      </div>
    </article>
  );
}
