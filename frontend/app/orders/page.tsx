"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Receipt } from "lucide-react";
import { OrderCard } from "@/components/orders/OrderCard";
import { PageShell } from "@/components/ui/AppHeader";
import { AuthGuard } from "@/components/ui/AuthGuard";
import { buttonClass } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { SkeletonList } from "@/components/ui/Skeleton";
import { api, getErrorMessage } from "@/lib/api";
import type { OrderView } from "@/types/api";

function OrdersContent() {
  const [orders, setOrders] = useState<OrderView[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const res = await api.listOrders();
      setOrders(res.orders);
      setError(null);
    } catch (e) {
      setError(getErrorMessage(e));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <PageShell title="Your orders">
      {error ? (
        <ErrorBanner
          action={
            <button type="button" className="font-semibold underline" onClick={() => void load()}>
              Try again
            </button>
          }
        >
          {error}
        </ErrorBanner>
      ) : orders === null ? (
        <SkeletonList rows={3} />
      ) : orders.length === 0 ? (
        <div className="card">
          <EmptyState
            icon={<Receipt className="h-6 w-6" aria-hidden="true" />}
            title="No orders yet"
            description="Once you place an order it will show up here."
            action={
              <Link href="/genie" className={buttonClass("primary", "md")}>
                Make a wish
              </Link>
            }
          />
        </div>
      ) : (
        <ul className="space-y-3">
          {orders.map((o) => (
            <li key={o.id}>
              <OrderCard order={o} />
            </li>
          ))}
        </ul>
      )}
    </PageShell>
  );
}

export default function OrdersPage() {
  return (
    <AuthGuard>
      <OrdersContent />
    </AuthGuard>
  );
}
