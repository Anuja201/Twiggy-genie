import { AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import type { ToolStep } from "@/hooks/useChatStream";
import { cn } from "@/lib/format";

/** Visible trace of tool calls. Shows only the label, tool name and server summary; never arguments or credentials. */
export function ToolTrace({ steps }: { steps: ToolStep[] }) {
  if (steps.length === 0) return null;
  return (
    <ul className="mb-2 space-y-1.5" aria-label="What the genie is doing">
      {steps.map((s) => (
        <li
          key={s.id}
          className={cn(
            "flex items-start gap-2 rounded-lg border px-3 py-1.5 text-xs",
            s.status === "error" ? "border-chili/30 bg-chili-soft/60 text-chili-dark" : "border-line bg-cream text-ink-soft",
          )}
        >
          <span className="mt-0.5 shrink-0">
            {s.status === "running" ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin text-saffron-dark" aria-hidden="true" />
            ) : s.status === "done" ? (
              <CheckCircle2 className="h-3.5 w-3.5 text-leaf" aria-hidden="true" />
            ) : (
              <AlertCircle className="h-3.5 w-3.5" aria-hidden="true" />
            )}
          </span>
          <span className="min-w-0 flex-1">
            <span className="font-medium text-ink">
              {s.label}
              {s.status === "running" ? "..." : ""}
            </span>{" "}
            <span className="font-mono text-[11px]">Calling {s.name}</span>
            <span className="sr-only">
              {s.status === "running" ? " (running)" : s.status === "done" ? " (done)" : " (failed)"}
            </span>
            {s.summary && s.status !== "running" && <span className="block text-[11px]">{s.summary}</span>}
          </span>
        </li>
      ))}
    </ul>
  );
}
