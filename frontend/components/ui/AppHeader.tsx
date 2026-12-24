"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { ArrowLeft, LogOut } from "lucide-react";
import { Logo } from "@/components/ui/Logo";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/format";

const LINKS = [
  { href: "/genie", label: "Genie" },
  { href: "/cart", label: "Cart" },
  { href: "/orders", label: "Orders" },
  { href: "/profile", label: "Profile" },
];

/** Top navigation for the signed-in pages other than /genie. */
export function AppHeader() {
  const pathname = usePathname();
  const { logout } = useAuth();
  return (
    <header className="sticky top-0 z-30 border-b border-line bg-cream/95 backdrop-blur-xl">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-4 gap-y-2 px-4 py-3 sm:px-6">
        <Logo href="/genie" />
        <nav aria-label="Main" className="order-3 flex w-full items-center gap-1 overflow-x-auto pb-0.5 sm:order-none sm:w-auto sm:pb-0">
          {LINKS.map((l) => {
            const active = pathname === l.href || pathname.startsWith(`${l.href}/`);
            return (
              <Link
                key={l.href}
                href={l.href}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "shrink-0 rounded-full px-3 py-2 text-xs font-semibold transition-colors sm:px-3.5 sm:text-sm",
                  active ? "bg-ink text-cream shadow-lift" : "text-ink-soft hover:bg-paper hover:text-ink",
                )}
              >
                {l.label}
              </Link>
            );
          })}
          <button
            type="button"
            onClick={() => void logout()}
            aria-label="Log out"
            className="rounded-full p-2 text-ink-soft transition hover:bg-chili-soft hover:text-chili-dark"
          >
            <LogOut className="h-4 w-4" aria-hidden="true" />
          </button>
        </nav>
      </div>
    </header>
  );
}

export function PageShell({ title, subtitle, children }: { title: string; subtitle?: string; children: ReactNode }) {
  return (
    <>
      <AppHeader />
      <main className="mx-auto w-full max-w-6xl px-4 py-7 sm:px-6 sm:py-10">
        <div className="mb-6 flex items-end justify-between gap-4 border-b border-line/80 pb-5 sm:mb-8 sm:pb-6">
          <div><p className="mb-1 text-[11px] font-bold uppercase tracking-[0.16em] text-chili-dark">Twiggy Genie</p><h1 className="font-display text-3xl font-semibold tracking-tight sm:text-4xl">{title}</h1>{subtitle && <p className="mt-2 max-w-2xl text-sm leading-6 text-ink-soft">{subtitle}</p>}</div>
          <Link href="/genie" className="hidden items-center gap-1.5 rounded-full border border-line bg-paper px-3.5 py-2 text-xs font-semibold text-ink-soft transition hover:border-chili hover:text-chili-dark sm:inline-flex"><ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> Back to Genie</Link>
        </div>
        <div>{children}</div>
      </main>
    </>
  );
}
