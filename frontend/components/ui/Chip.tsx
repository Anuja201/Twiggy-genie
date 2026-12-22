import { Check } from "lucide-react";
import { cn } from "@/lib/format";

interface ChipProps {
  selected: boolean;
  onToggle: () => void;
  children: string;
  disabled?: boolean;
}

export function Chip({ selected, onToggle, children, disabled }: ChipProps) {
  return (
    <button
      type="button"
      role="checkbox"
      aria-checked={selected}
      disabled={disabled}
      onClick={onToggle}
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-chili disabled:opacity-50",
        selected ? "border-chili bg-chili-soft text-chili-dark" : "border-line bg-paper text-ink-soft hover:border-saffron",
      )}
    >
      {selected && <Check className="h-3.5 w-3.5" aria-hidden="true" />}
      {children}
    </button>
  );
}

interface ChipGroupProps {
  label: string;
  options: { value: string; label: string }[];
  value: string[];
  onChange: (v: string[]) => void;
  hint?: string;
}

export function ChipGroup({ label, options, value, onChange, hint }: ChipGroupProps) {
  const toggle = (v: string) => onChange(value.includes(v) ? value.filter((x) => x !== v) : [...value, v]);
  return (
    <fieldset>
      <legend className="mb-1.5 text-sm font-medium text-ink">{label}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map((o) => (
          <Chip key={o.value} selected={value.includes(o.value)} onToggle={() => toggle(o.value)}>
            {o.label}
          </Chip>
        ))}
      </div>
      {hint && <p className="mt-1.5 text-xs text-ink-soft">{hint}</p>}
    </fieldset>
  );
}
