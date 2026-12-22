"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, getErrorMessage, openStream } from "@/lib/api";
import { readSSE } from "@/lib/sse";
import { TERMINAL_STATUSES } from "@/lib/constants";
import type { OrderView } from "@/types/api";

export type LiveMode = "connecting" | "live" | "polling" | "ended";

/** Loads an order and keeps it fresh: SSE (fetch + ReadableStream, with auth header) with a 5s polling fallback. */
export function useOrder(id: string) {
  const [order, setOrder] = useState<OrderView | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<LiveMode>("connecting");
  const [cancelling, setCancelling] = useState(false);
  const statusRef = useRef<string | null>(null);

  const load = useCallback(async (): Promise<OrderView | null> => {
    try {
      const o = await api.getOrder(id);
      statusRef.current = o.status;
      setOrder(o);
      setError(null);
      return o;
    } catch (e) {
      setError(getErrorMessage(e));
      return null;
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    let cancelled = false;
    const ctrl = new AbortController();
    let pollTimer: ReturnType<typeof setInterval> | null = null;

    const isTerminal = () => statusRef.current !== null && TERMINAL_STATUSES.includes(statusRef.current);

    const startPolling = () => {
      if (pollTimer || cancelled) return;
      if (isTerminal()) {
        setMode("ended");
        return;
      }
      setMode("polling");
      pollTimer = setInterval(async () => {
        await load();
        if (isTerminal() && pollTimer) {
          clearInterval(pollTimer);
          pollTimer = null;
          if (!cancelled) setMode("ended");
        }
      }, 5000);
    };

    (async () => {
      const first = await load();
      if (cancelled) return;
      if (first && TERMINAL_STATUSES.includes(first.status)) {
        setMode("ended");
        return;
      }
      try {
        const res = await openStream(api.orderEventsPath(id), { method: "GET", signal: ctrl.signal });
        if (cancelled) return;
        setMode("live");
        for await (const frame of readSSE(res.body as ReadableStream<Uint8Array>)) {
          if (cancelled) return;
          if (frame.event === "status") await load(); // refetch: history + can_cancel come from the server
        }
      } catch {
        /* aborted or stream failed: fall through to polling */
      }
      if (cancelled) return;
      await load();
      startPolling();
    })();

    return () => {
      cancelled = true;
      ctrl.abort();
      if (pollTimer) clearInterval(pollTimer);
    };
  }, [id, load]);

  const cancel = useCallback(
    async (reason?: string): Promise<{ ok: boolean; message?: string }> => {
      setCancelling(true);
      try {
        const o = await api.cancelOrder(id, reason);
        statusRef.current = o.status;
        setOrder(o);
        return { ok: true };
      } catch (e) {
        return { ok: false, message: getErrorMessage(e) };
      } finally {
        setCancelling(false);
      }
    },
    [id],
  );

  return { order, loading, error, mode, cancelling, cancel, reload: load };
}
