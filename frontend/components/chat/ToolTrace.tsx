import { AlertCircle, CheckCircle2, ChevronDown, Loader2 } from "lucide-react";
import type { ToolStep } from "@/hooks/useChatStream";
import { cn } from "@/lib/format";

/** Compact live progress with a single expandable summary after tool work completes. */
export function ToolTrace({ steps }: { steps: ToolStep[] }) {
  if (steps.length === 0) return null;

  const running = steps.filter((step) => step.status === "running");
  const finished = steps.filter((step) => step.status !== "running");
  const errors = steps.filter((step) => step.status === "error" || step.status === "interrupted");
  const active = running[running.length - 1];

  return (
    <div className="mb-2 space-y-1.5" aria-label="What the genie is doing">
      {active && (
        <div className="flex items-center gap-2 rounded-lg border border-line bg-cream px-3 py-2 text-xs text-ink-soft" role="status" aria-live="polite">
          <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin text-saffron-dark" aria-hidden="true" />
          <span className="font-medium text-ink">{active.label}</span>
          {running.length > 1 && <span>and {running.length - 1} more</span>}
        </div>
      )}

      {errors.map((step) => (
        <div key={step.id} role="alert" className="flex items-start gap-2 rounded-lg border border-chili/30 bg-chili-soft/60 px-3 py-2 text-xs text-chili-dark">
          <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span><span className="font-semibold">{step.label}</span>{step.summary ? ` — ${step.summary}` : " failed"}</span>
        </div>
      ))}

      {finished.length > 0 && (
        <details className="group rounded-lg border border-line bg-cream text-xs text-ink-soft">
          <summary className="flex cursor-pointer list-none items-center gap-2 px-3 py-2 [&::-webkit-details-marker]:hidden">
            <CheckCircle2 className={cn("h-3.5 w-3.5 shrink-0", errors.length ? "text-chili-dark" : "text-leaf")} aria-hidden="true" />
            <span className="font-medium text-ink">Activity · {finished.length} {finished.length === 1 ? "tool call" : "tool calls"}</span>
            <ChevronDown className="ml-auto h-3.5 w-3.5 transition-transform group-open:rotate-180" aria-hidden="true" />
          </summary>
          <ul className="space-y-1 border-t border-line px-3 py-2">
            {finished.map((step) => (
              <li key={step.id} className="flex items-start gap-2">
                {step.status === "done" ? (
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-leaf" aria-hidden="true" />
                ) : (
                  <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-chili-dark" aria-hidden="true" />
                )}
                <span><span className="font-medium text-ink">{step.label}</span>{step.summary ? ` — ${step.summary}` : ""}</span>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
