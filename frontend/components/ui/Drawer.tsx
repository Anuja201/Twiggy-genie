"use client";

import { useEffect, useRef, type ReactNode } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { X } from "lucide-react";
import { cn } from "@/lib/format";

interface DrawerProps {
  open: boolean;
  onClose: () => void;
  side: "left" | "right";
  label: string;
  children: ReactNode;
  className?: string;
}

export function Drawer({ open, onClose, side, label, children, className }: DrawerProps) {
  const panelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    panelRef.current?.focus();
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  const offscreen = side === "left" ? "-100%" : "100%";

  return (
    <AnimatePresence>
      {open && (
        <div className={cn("fixed inset-0 z-50", className)}>
          <motion.div
            className="absolute inset-0 bg-ink/40"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            aria-hidden="true"
          />
          <motion.div
            ref={panelRef}
            role="dialog"
            aria-modal="true"
            aria-label={label}
            tabIndex={-1}
            className={cn(
              "absolute inset-y-0 flex w-[88vw] max-w-sm flex-col bg-paper shadow-pop outline-none",
              side === "left" ? "left-0" : "right-0",
            )}
            initial={{ x: offscreen }}
            animate={{ x: 0 }}
            exit={{ x: offscreen }}
            transition={{ type: "tween", duration: 0.22 }}
          >
            <button
              type="button"
              onClick={onClose}
              aria-label={`Close ${label}`}
              className="absolute right-3 top-3 z-10 rounded-lg p-1.5 text-ink-soft hover:bg-saffron-soft"
            >
              <X className="h-5 w-5" aria-hidden="true" />
            </button>
            {children}
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}
