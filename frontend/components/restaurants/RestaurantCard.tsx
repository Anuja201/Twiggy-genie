import { ArrowRight, Clock, MapPin, Star } from "lucide-react";
import { DishCard } from "@/components/restaurants/DishCard";
import { FoodArtwork } from "@/components/ui/FoodArtwork";
import { cn } from "@/lib/format";
import type { DishCard as DishCardData, RestaurantCardData, RestaurantInfo } from "@/types/api";

export function RestaurantHeader({ r, eta }: { r: RestaurantInfo; eta?: number | null }) {
  return (
    <div className="min-w-0 flex-1">
        <div className="flex items-start justify-between gap-2">
          <h3 className="truncate font-display text-lg font-semibold leading-tight text-ink">{r.name}</h3>
          <span
            className={cn(
              "shrink-0 rounded-full px-2 py-0.5 text-xs font-medium",
              r.is_open ? "bg-leaf-soft text-leaf" : "bg-line text-ink-soft",
            )}
          >
            {r.is_open ? "Open" : "Closed"}
          </span>
        </div>
        <p className="text-sm text-ink-soft">
          {r.cuisine}, {r.price_band}
        </p>
        <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs text-ink-soft">
          <span className="inline-flex items-center gap-1">
            <Star className="h-3.5 w-3.5 fill-saffron text-saffron" aria-hidden="true" />
            <span className="sr-only">Rating </span>
            {r.rating.toFixed(1)}
          </span>
          {eta !== null && eta !== undefined && (
            <span className="inline-flex items-center gap-1">
              <Clock className="h-3.5 w-3.5" aria-hidden="true" />
              about {eta} min
            </span>
          )}
          {r.distance_km !== null && (
            <span className="inline-flex items-center gap-1">
              <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
              {r.distance_km.toFixed(1)} km
            </span>
          )}
        </div>
    </div>
  );
}

interface Props {
  restaurant: RestaurantCardData;
  onAddDish?: (d: DishCardData) => Promise<void> | void;
  onViewMenu?: (r: RestaurantCardData) => void;
}

export function RestaurantCard({ restaurant: r, onAddDish, onViewMenu }: Props) {
  return (
    <article className="group overflow-hidden rounded-2xl border border-line bg-paper shadow-lift transition duration-200 hover:-translate-y-0.5 hover:shadow-pop">
      <div className="relative h-36 overflow-hidden sm:h-44">
        <FoodArtwork className="h-full w-full transition duration-500 group-hover:scale-[1.03]" />
        <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-ink/55 to-transparent px-4 pb-3 pt-10">
          <span className="rounded-full border border-white/40 bg-paper/90 px-2.5 py-1 text-[11px] font-semibold text-ink">Illustrated food image</span>
        </div>
      </div>
      <div className="p-4 sm:p-5">
        <div className="flex items-start gap-3">
          <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-chili-soft text-sm font-bold text-chili-dark">{r.name.charAt(0).toUpperCase()}</div>
          <RestaurantHeader r={r} eta={r.eta_minutes} />
        </div>
        {r.description && <p className="mt-3 line-clamp-2 text-sm leading-6 text-ink-soft">{r.description}</p>}
      {r.matching_dishes.length > 0 && (
        <div className="mt-4 space-y-2">
          <p className="text-[11px] font-bold uppercase tracking-wider text-ink-soft">Matching dishes</p>
          {r.matching_dishes.map((d) => <DishCard key={d.id} dish={d} onAdd={onAddDish} compact />)}
        </div>
      )}
      <p className="mt-3 text-[11px] leading-5 text-ink-soft">{r.eta_note}</p>
      {onViewMenu && (
        <button
          type="button"
          onClick={() => onViewMenu(r)}
          className="mt-2 inline-flex min-h-10 items-center gap-2 rounded-full border border-line px-4 text-sm font-semibold text-chili-dark transition hover:border-chili hover:bg-chili-soft/50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-chili"
        >
          View menu <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
        </button>
      )}
      </div>
    </article>
  );
}
