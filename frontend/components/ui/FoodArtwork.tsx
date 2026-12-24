import Image from "next/image";
import { cn } from "@/lib/format";

/** Neutral local illustration used where catalog records have no image field. */
export function FoodArtwork({ className, priority = false }: { className?: string; priority?: boolean }) {
  return (
    <div className={cn("relative overflow-hidden bg-[#f2e3cf]", className)}>
      <Image
        src="/twiggy-food-hero.svg"
        alt="Illustration of a colorful meal in a ceramic bowl"
        fill
        priority={priority}
        sizes="(max-width: 768px) 100vw, 50vw"
        className="object-cover"
      />
    </div>
  );
}
