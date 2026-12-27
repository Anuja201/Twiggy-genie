"use client";

import { useCallback, useState } from "react";
import Link from "next/link";
import { LogOut, Menu, MessageSquarePlus, ShoppingBag, UserRound } from "lucide-react";
import { ChatWindow } from "@/components/chat/ChatWindow";
import { CartPanel } from "@/components/cart/CartPanel";
import { AuthGuard } from "@/components/ui/AuthGuard";
import { Drawer } from "@/components/ui/Drawer";
import { Logo } from "@/components/ui/Logo";
import { useCart } from "@/hooks/useCart";
import { useChatStream } from "@/hooks/useChatStream";
import { useConversations } from "@/hooks/useConversations";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/format";
import type { ConversationSummary } from "@/types/api";

interface SidebarProps {
  items: ConversationSummary[];
  loading: boolean;
  error: string | null;
  activeId: string | null;
  onNew: () => void;
  onPick: (id: string) => void;
}

function Sidebar({ items, loading, error, activeId, onNew, onPick }: SidebarProps) {
  const { user, logout } = useAuth();
  return (
    <div className="genie-sidebar flex h-full min-h-0 flex-col">
      <div className="px-4 py-4 pr-12 lg:pr-4">
        <Logo href="/genie" />
      </div>
      <div className="px-3">
        <button
          type="button"
          onClick={onNew}
          className="genie-new-button flex w-full items-center justify-center gap-2 rounded-xl bg-chili px-4 py-3 text-sm font-semibold text-white shadow-lift transition duration-200 hover:-translate-y-0.5 hover:bg-chili-dark hover:shadow-pop"
        >
          <MessageSquarePlus className="h-4 w-4" aria-hidden="true" />
          New conversation
        </button>
      </div>
      <nav aria-label="Conversation history" className="mt-5 min-h-0 flex-1 overflow-y-auto px-3">
        <p className="px-2 pb-2 text-[10px] font-bold uppercase tracking-[0.16em] text-ink-soft">Recent conversations</p>
        {loading ? (
          <p className="px-2 py-2 text-sm text-ink-soft">Loading...</p>
        ) : error ? (
          <p role="alert" className="px-2 py-2 text-sm text-chili-dark">
            {error}
          </p>
        ) : items.length === 0 ? (
          <p className="px-2 py-2 text-sm text-ink-soft">No conversations yet.</p>
        ) : (
          <ul className="space-y-0.5">
            {items.map((c) => (
              <li key={c.id}>
                <button
                  type="button"
                  onClick={() => onPick(c.id)}
                  aria-current={c.id === activeId ? "true" : undefined}
                  className={cn(
                    "w-full truncate rounded-xl px-3 py-2.5 text-left text-sm transition-colors",
                    c.id === activeId ? "bg-cream font-semibold text-ink ring-1 ring-line" : "text-ink-soft hover:bg-cream hover:text-ink",
                  )}
                >
                  {c.title || "Untitled"}
                </button>
              </li>
            ))}
          </ul>
        )}
      </nav>
      <div className="space-y-1 border-t border-line bg-paper/70 p-3">
        <Link
          href="/profile"
          className="flex items-center gap-2 rounded-lg px-2.5 py-2 text-sm text-ink-soft hover:bg-saffron-soft hover:text-ink"
        >
          <UserRound className="h-4 w-4" aria-hidden="true" />
          <span className="min-w-0 flex-1 truncate">{user?.name ?? "Profile"}</span>
        </Link>
        <Link href="/orders" className="flex items-center gap-2 rounded-lg px-2.5 py-2 text-sm text-ink-soft hover:bg-saffron-soft hover:text-ink">
          <ShoppingBag className="h-4 w-4" aria-hidden="true" />
          My orders
        </Link>
        <button
          type="button"
          onClick={() => void logout()}
          className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-sm text-ink-soft hover:bg-chili-soft hover:text-chili-dark"
        >
          <LogOut className="h-4 w-4" aria-hidden="true" />
          Log out
        </button>
      </div>
    </div>
  );
}

function GenieApp() {
  const { user } = useAuth();
  const cartApi = useCart();
  const convs = useConversations();
  const chat = useChatStream({
    onCartChanged: (snapshot) => (snapshot ? cartApi.applySnapshot(snapshot) : void cartApi.refetch()),
    onConversationSaved: convs.refresh,
  });
  const [menuOpen, setMenuOpen] = useState(false);
  const [cartOpen, setCartOpen] = useState(false);

  const closeMenu = useCallback(() => setMenuOpen(false), []);
  const closeCart = useCallback(() => setCartOpen(false), []);

  const { reset, load } = chat;
  const onNew = useCallback(() => {
    reset();
    setMenuOpen(false);
  }, [reset]);
  const onPick = useCallback(
    (id: string) => {
      void load(id);
      setMenuOpen(false);
    },
    [load],
  );

  const sidebar = (
    <Sidebar
      items={convs.items}
      loading={convs.loading}
      error={convs.error}
      activeId={chat.conversationId}
      onNew={onNew}
      onPick={onPick}
    />
  );
  const itemCount = cartApi.cart?.items.reduce((n, i) => n + i.quantity, 0) ?? 0;

  return (
    <div className="genie-dark-shell flex h-[100dvh] overflow-hidden">
      <aside className="genie-history-rail hidden w-64 shrink-0 border-r border-line bg-paper/80 xl:w-72 lg:block" aria-label="Sidebar">
        {sidebar}
      </aside>

      <main className="flex min-w-0 flex-1 flex-col">
        <header className="genie-mobile-topbar flex items-center justify-between border-b border-line bg-paper/80 px-3 py-2 lg:hidden">
          <button
            type="button"
            onClick={() => setMenuOpen(true)}
            aria-label="Open menu and history"
            className="rounded-lg p-2 text-ink hover:bg-saffron-soft"
          >
            <Menu className="h-5 w-5" aria-hidden="true" />
          </button>
          <Logo href="/genie" />
          <button
            type="button"
            onClick={() => setCartOpen(true)}
            aria-label={`Open cart, ${itemCount} ${itemCount === 1 ? "item" : "items"}`}
            className="relative rounded-lg p-2 text-ink hover:bg-saffron-soft"
          >
            <ShoppingBag className="h-5 w-5" aria-hidden="true" />
            {itemCount > 0 && (
              <span
                aria-hidden="true"
                className="absolute -right-0.5 -top-0.5 flex h-4 min-w-[1rem] items-center justify-center rounded-full bg-chili px-1 text-[10px] font-bold text-white"
              >
                {itemCount}
              </span>
            )}
          </button>
        </header>
        <div className="min-h-0 flex-1">
          <ChatWindow chat={chat} cartApi={cartApi} userName={user?.name} />
        </div>
      </main>

      <aside className="genie-cart-rail hidden w-[21rem] shrink-0 border-l border-line bg-paper/80 xl:w-[24rem] lg:block" aria-label="Cart">
        <CartPanel cartApi={cartApi} />
      </aside>

      <Drawer open={menuOpen} onClose={closeMenu} side="left" label="menu" className="genie-dark-drawer lg:hidden">
        {sidebar}
      </Drawer>
      <Drawer open={cartOpen} onClose={closeCart} side="right" label="cart" className="genie-dark-drawer lg:hidden">
        <CartPanel cartApi={cartApi} />
      </Drawer>
    </div>
  );
}

export default function GeniePage() {
  return (
    <AuthGuard>
      <GenieApp />
    </AuthGuard>
  );
}
