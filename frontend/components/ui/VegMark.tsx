import { cn } from "@/lib/format";

export function VegMark({ type, className }: { type: string; className?: string }) {
  const color = type === "veg" ? "#2F7A4F" : type === "egg" ? "#F2A20F" : "#D3361D";
  const label = type === "veg" ? "Vegetarian" : type === "egg" ? "Contains egg" : "Non-vegetarian";
  return (
    <span
      role="img"
      aria-label={label}
      title={label}
      className={cn("inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-[3px] border-[1.5px] bg-white", className)}
      style={{ borderColor: color }}
    >
      <span className="h-2 w-2 rounded-full" style={{ backgroundColor: color }} />
    </span>
  );
}
