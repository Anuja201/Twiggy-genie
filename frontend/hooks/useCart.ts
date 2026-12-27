"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, getErrorMessage } from "@/lib/api";
import { useToast } from "@/components/ui/Toast";
import type { CartView } from "@/types/api";

/** Cart state. The database (GET /api/cart) is the source of truth; every mutation returns / triggers a fresh CartView. */
export function useCart() {
  const toast = useToast();
  const [cart, setCart] = useState<CartView | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const seq = useRef(0);
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const refetch = useCallback(async () => {
    const mine = ++seq.current;
    try {
      const c = await api.getCart();
      if (!mounted.current || mine !== seq.current) return;
      setCart(c);
      setError(null);
    } catch (e) {
      if (!mounted.current || mine !== seq.current) return;
      setError(getErrorMessage(e));
    } finally {
      if (mounted.current && mine === seq.current) setLoading(false);
    }
  }, []);

  const applySnapshot = useCallback((snapshot: CartView) => {
    seq.current += 1; // invalidate any older in-flight GET
    if (!mounted.current) return;
    setCart(snapshot);
    setError(null);
    setLoading(false);
  }, []);

  useEffect(() => {
    void refetch();
  }, [refetch]);

  const mutate = useCallback(
    async (id: string, fn: () => Promise<CartView>): Promise<boolean> => {
      setBusyId(id);
      try {
        const c = await fn();
        seq.current += 1; // invalidate any in-flight older GET
        if (mounted.current) {
          setCart(c);
          setError(null);
        }
        return true;
      } catch (e) {
        toast.error(getErrorMessage(e));
        void refetch();
        return false;
      } finally {
        if (mounted.current) setBusyId(null);
      }
    },
    [toast, refetch],
  );

  const addItem = useCallback(
    (dishId: string, quantity = 1) => mutate(dishId, () => api.upsertCartItem(dishId, quantity, "add")),
    [mutate],
  );
  const setQuantity = useCallback(
    (dishId: string, quantity: number) => mutate(dishId, () => api.upsertCartItem(dishId, quantity, "set")),
    [mutate],
  );
  const removeItem = useCallback((dishId: string) => mutate(dishId, () => api.removeCartItem(dishId)), [mutate]);

  return { cart, loading, error, busyId, refetch, applySnapshot, addItem, setQuantity, removeItem };
}

export type CartApi = ReturnType<typeof useCart>;
