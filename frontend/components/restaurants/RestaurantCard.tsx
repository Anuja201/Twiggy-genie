import { Clock, MapPin, Star } from "lucide-react";
import { DishCard } from "@/components/restaurants/DishCard";
import { cn } from "@/lib/format";
import type { DishCard as DishCardData, RestaurantCardData, RestaurantInfo } from "@/types/api";

const TONES = [
  "from-chili to-saffron",
  "from-saffron to-chili",
  "from-leaf to-saffron",
  "from-ink to-chili",
  "from-chili-dark to-saffron",
];

function toneFor(name: string): string {
  let h = 0;
  for (let i = 0; i < name.length; i++) h = (h * 31 + name.charCodeAt(i)) >>> 0;
  return TONES[h % TONES.length];
}

export function RestaurantHeader({ r, eta }: { r: RestaurantInfo; eta?: number | null }) {
  return (
    <div className="flex gap-3">
      <div
        aria-hidden="true"
        className={cn(
          "flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br font-display text-2xl font-semibold text-white",
          toneFor(r.name),
        )}
      >
        {r.name.charAt(0).toUpperCase()}
      </div>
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
    <article className="card p-4">
      <RestaurantHeader r={r} eta={r.eta_minutes} />
      {r.description && <p className="mt-3 text-sm text-ink-soft">{r.description}</p>}
      {r.matching_dishes.length > 0 && (
        <div className="mt-3 space-y-2">
          <p className="text-xs font-medium text-ink-soft">Dishes that match</p>
          {r.matching_dishes.map((d) => (
            <DishCard key={d.id} dish={d} onAdd={onAddDish} compact />
          ))}
        </div>
      )}
      <p className="mt-3 text-[11px] text-ink-soft">{r.eta_note}</p>
      {onViewMenu && (
        <button
          type="button"
          onClick={() => onViewMenu(r)}
          className="mt-2 text-sm font-semibold text-chili-dark underline-offset-2 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-chili"
        >
          Show full menu
        </button>
      )}
    </article>
  );
}
