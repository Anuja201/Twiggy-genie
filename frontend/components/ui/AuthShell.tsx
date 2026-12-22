import type { ReactNode } from "react";
import { Logo } from "@/components/ui/Logo";

export function AuthShell({ title, subtitle, children, wide }: { title: string; subtitle: string; children: ReactNode; wide?: boolean }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      <aside className="relative hidden overflow-hidden bg-ink p-10 text-cream lg:flex lg:flex-col lg:justify-between">
        <div className="[&_span]:text-cream">
          <Logo />
        </div>
        <div className="relative z-10 max-w-sm">
          <p className="font-display text-4xl font-medium leading-tight">
            Tell it what you want. Check every rupee. Then say yes.
          </p>
          <p className="mt-4 text-sm text-cream/70">
            Nothing is ordered until you confirm the preview with its full price breakdown.
          </p>
        </div>
        <div aria-hidden="true" className="absolute -bottom-24 -right-24 h-80 w-80 rounded-full bg-chili/80 blur-sm" />
        <div aria-hidden="true" className="absolute -bottom-10 right-32 h-40 w-40 rounded-full bg-saffron" />
      </aside>
      <main className="flex items-start justify-center px-4 py-10 sm:px-8 lg:items-center">
        <div className={wide ? "w-full max-w-xl" : "w-full max-w-md"}>
          <div className="mb-8 lg:hidden">
            <Logo />
          </div>
          <h1 className="font-display text-3xl font-semibold text-ink">{title}</h1>
          <p className="mb-7 mt-1.5 text-sm text-ink-soft">{subtitle}</p>
          {children}
        </div>
      </main>
    </div>
  );
}
