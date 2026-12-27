import Image from "next/image";
import { useEffect, useState } from "react";
import { ArrowRight, Clock, MapPin, Star, Store } from "lucide-react";
import { DishCard } from "@/components/restaurants/DishCard";
import { cn } from "@/lib/format";
import type { DishCard as DishCardData, RestaurantCardData, RestaurantInfo } from "@/types/api";

const RESTAURANT_IMAGE_FALLBACK = "/images/restaurant-interior.jpg";

function restaurantCoverImage(restaurant: RestaurantCardData): string | null {
  const imageFields = restaurant as RestaurantCardData & {
    cover_image_url?: unknown;
    image_url?: unknown;
    cover_image?: unknown;
  };
  const candidate = [imageFields.cover_image_url, imageFields.image_url, imageFields.cover_image]
    .find((value): value is string => typeof value === "string" && value.trim().length > 0)?.trim();

  if (!candidate) return null;
  if (candidate.startsWith("/") || /^https?:\/\//i.test(candidate)) return candidate;
  return null;
}

function RestaurantCover({ restaurant }: { restaurant: RestaurantCardData }) {
  const source = restaurantCoverImage(restaurant);
  const [imageState, setImageState] = useState<"primary" | "fallback" | "none">(source ? "primary" : "fallback");

  useEffect(() => {
    setImageState(source ? "primary" : "fallback");
  }, [source]);

  const image = imageState === "primary" ? source : imageState === "fallback" ? RESTAURANT_IMAGE_FALLBACK : null;

  return (
    <div className="restaurant-card-image relative h-24 overflow-hidden rounded-t-2xl sm:h-28">
      {image ? (
        <Image
          src={image}
          alt={`${restaurant.name} restaurant interior`}
          fill
          unoptimized
          sizes="(max-width: 700px) 100vw, (max-width: 1199px) 80vw, 50vw"
          className="object-cover"
          onError={() => setImageState(imageState === "primary" ? "fallback" : "none")}
        />
      ) : (
        <div className="restaurant-image-unavailable" role="img" aria-label={`Photo unavailable for ${restaurant.name}`}>
          <Store className="h-7 w-7" aria-hidden="true" />
          <span>Restaurant photo unavailable</span>
        </div>
      )}
    </div>
  );
}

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
        <p className="text-sm leading-5 text-ink-soft">
          {r.city} <span aria-hidden="true">·</span> {r.cuisine} <span aria-hidden="true">·</span> {r.price_band}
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
    <article className="restaurant-card group overflow-hidden rounded-2xl border border-line bg-paper shadow-lift transition duration-200 hover:-translate-y-0.5 hover:shadow-pop">
      <RestaurantCover restaurant={r} />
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
