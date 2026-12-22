import type { ReactNode } from "react";
import { AlertTriangle } from "lucide-react";
import { cn } from "@/lib/format";

interface ErrorBannerProps {
  title?: string;
  children: ReactNode;
  action?: ReactNode;
  tone?: "error" | "warning";
  className?: string;
}

export function ErrorBanner({ title, children, action, tone = "error", className }: ErrorBannerProps) {
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={cn(
        "flex items-start gap-3 rounded-xl border px-4 py-3 text-sm",
        tone === "error" ? "border-chili/40 bg-chili-soft text-chili-dark" : "border-saffron/60 bg-saffron-soft text-saffron-dark",
        className,
      )}
    >
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
      <div className="min-w-0 flex-1">
        {title && <p className="font-semibold">{title}</p>}
        <div>{children}</div>
        {action && <div className="mt-2">{action}</div>}
      </div>
    </div>
  );
}
