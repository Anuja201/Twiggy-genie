import Link from "next/link";
import { cn } from "@/lib/format";

export function LampMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden="true">
      <rect width="32" height="32" rx="9" fill="#D3361D" />
      <path d="M7 19c0-3 3-5 7-5h6c2 0 3 1 3 2.5S21.500 19 20 19h-1l1.500 3H9.500L8 19z" fill="#FFFAF0" />
      <path d="M22 14c.5-2 2-3 4-3-.5 1.500-1.500 2.500-3 3z" fill="#F2A20F" />
      <path d="M14 11c0-2 1-3.500 2.500-4.500C16.500 8.500 16 10 14 11z" fill="#F2A20F" />
    </svg>
  );
}

export function Logo({ href = "/", className }: { href?: string; className?: string }) {
  return (
    <Link href={href} className={cn("inline-flex items-center gap-2.5 rounded-lg", className)} aria-label="Twiggy Genie home">
      <LampMark className="h-8 w-8" />
      <span className="font-display text-xl font-semibold tracking-tight text-ink">Twiggy Genie</span>
    </Link>
  );
}
