"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, getErrorMessage, openStream } from "@/lib/api";
import { parseFrameJSON, readSSE, type SSEFrame } from "@/lib/sse";
import { uid } from "@/lib/format";
import type {
  DishCard,
  MenuResponse,
  OrderPreview,
  OrderView,
  RestaurantCardData,
  RestaurantInfo,
  CartView,
  ToolCallEvent,
  ToolResultEvent,
} from "@/types/api";

export interface ToolStep {
  id: string;
  name: string;
  label: string;
  status: "running" | "done" | "error" | "interrupted";
  summary?: string;
}

export type ChatCard =
  | { key: string; kind: "restaurants"; restaurants: RestaurantCardData[] }
  | { key: string; kind: "menu"; restaurant: RestaurantInfo; dishes: DishCard[] }
  | { key: string; kind: "preview"; preview: OrderPreview }
  | { key: string; kind: "order"; order: OrderView };

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  tools: ToolStep[];
  cards: ChatCard[];
  error?: string;
  streaming?: boolean;
}

interface Options {
  /** Receives the cart snapshot emitted by chat, or no value when a fallback refetch is needed. */
  onCartChanged: (cart?: CartView) => void;
  onConversationSaved?: () => void;
}

function upsertCard(cards: ChatCard[], card: ChatCard): ChatCard[] {
  const i = cards.findIndex((c) => c.key === card.key);
  if (i === -1) return [...cards, card];
  const next = cards.slice();
  next[i] = card;
  return next;
}

function cardFromToolResult(ev: ToolResultEvent): ChatCard | null {
  if (!ev.ok || !ev.data) return null;
  const d = ev.data;
  switch (ev.name) {
    case "search_restaurants": {
      const list = (d as { restaurants?: RestaurantCardData[] }).restaurants;
      if (Array.isArray(list) && list.length > 0) return { key: `restaurants:${ev.id}`, kind: "restaurants", restaurants: list };
      return null;
    }
    case "get_menu": {
      const m = d as Partial<MenuResponse>;
      if (m.restaurant && Array.isArray(m.dishes)) return { key: `menu:${ev.id}`, kind: "menu", restaurant: m.restaurant, dishes: m.dishes };
      return null;
    }
    case "preview_order": {
      const p = d as unknown as OrderPreview;
      if (p.confirmation_id) return { key: `preview:${p.confirmation_id}`, kind: "preview", preview: p };
      return null;
    }
    case "place_order":
    case "track_order":
    case "cancel_order": {
      const o = (d as { order?: OrderView }).order;
      if (o && o.id) return { key: `order:${o.id}`, kind: "order", order: o };
      return null;
    }
    default:
      return null;
  }
}

export function useChatStream({ onCartChanged, onConversationSaved }: Options) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const convRef = useRef<string | null>(null);
  const cbRef = useRef({ onCartChanged, onConversationSaved });
  cbRef.current = { onCartChanged, onConversationSaved };

  useEffect(() => () => abortRef.current?.abort(), []);

  const patch = useCallback((id: string, fn: (m: ChatMessage) => ChatMessage) => {
    setMessages((ms) => ms.map((m) => (m.id === id ? fn(m) : m)));
  }, []);

  const handleFrame = useCallback(
    (aid: string, frame: SSEFrame) => {
      switch (frame.event) {
        case "conversation":
        case "done": {
          const d = parseFrameJSON<{ conversation_id?: string }>(frame);
          if (d?.conversation_id) {
            convRef.current = d.conversation_id;
            setConversationId(d.conversation_id);
          }
          if (frame.event === "done") cbRef.current.onConversationSaved?.();
          break;
        }
        case "token": {
          const d = parseFrameJSON<{ text?: string }>(frame);
          if (d?.text) patch(aid, (m) => ({ ...m, content: m.content + d.text }));
          break;
        }
        case "tool_call": {
          const d = parseFrameJSON<ToolCallEvent>(frame);
          if (!d || !d.id) break;
          const name = d.name?.trim() || "tool";
          const step: ToolStep = { id: d.id, name, label: d.label?.trim() || name.replaceAll("_", " "), status: "running" };
          patch(aid, (m) => ({
            ...m,
            tools: m.tools.some((t) => t.id === d.id) ? m.tools.map((t) => (t.id === d.id ? step : t)) : [...m.tools, step],
          }));
          break;
        }
        case "tool_result": {
          const d = parseFrameJSON<ToolResultEvent>(frame);
          if (!d) break;
          const card = cardFromToolResult(d);
          patch(aid, (m) => {
            const prior = m.tools.find((t) => t.id === d.id);
            const status: ToolStep["status"] = d.ok ? "done" : "error";
            const name = d.name?.trim() || prior?.name || "tool";
            const label = name === "tool" ? prior?.label || "Tool activity" : name.replaceAll("_", " ");
            const tools = prior
              ? m.tools.map((t) => (t.id === d.id ? { ...t, name, label, status, summary: d.summary } : t))
              : [...m.tools, { id: d.id, name, label, status, summary: d.summary }];
            return { ...m, tools, cards: card ? upsertCard(m.cards, card) : m.cards };
          });
          break;
        }
        case "cart":
          break;
        case "preview": {
          const p = parseFrameJSON<OrderPreview>(frame);
          if (p && p.confirmation_id) {
            patch(aid, (m) => ({
              ...m,
              cards: upsertCard(m.cards, { key: `preview:${p.confirmation_id}`, kind: "preview", preview: p }),
            }));
          }
          break;
        }
        case "order": {
          const o = parseFrameJSON<OrderView>(frame);
          if (o && o.id) {
            patch(aid, (m) => ({ ...m, cards: upsertCard(m.cards, { key: `order:${o.id}`, kind: "order", order: o }) }));
          }
          break;
        }
        case "error": {
          const d = parseFrameJSON<{ message?: string }>(frame);
          patch(aid, (m) => ({ ...m, error: d?.message || "The genie hit a problem. Try again." }));
          break;
        }
        default:
          break; // unknown events (heartbeat etc.) are ignored
      }
    },
    [patch],
  );

  const send = useCallback(
    async (text: string) => {
      const message = text.trim();
      if (!message || busy) return;
      const aid = uid("a");
      setMessages((ms) => [
        ...ms,
        { id: uid("u"), role: "user", content: message, tools: [], cards: [] },
        { id: aid, role: "assistant", content: "", tools: [], cards: [], streaming: true },
      ]);
      setBusy(true);
      const ctrl = new AbortController();
      abortRef.current = ctrl;
      let receivedDone = false;
      let cartRefreshPending = false;
      try {
        const res = await openStream(api.chatPath, {
          method: "POST",
          body: { conversation_id: convRef.current, message },
          signal: ctrl.signal,
        });
        for await (const frame of readSSE(res.body as ReadableStream<Uint8Array>)) {
          if (frame.event === "done") receivedDone = true;
          if (frame.event === "tool_result") {
            const result = parseFrameJSON<ToolResultEvent>(frame);
            if (result?.cart_changed) cartRefreshPending = true;
          } else if (frame.event === "cart") {
            const snapshot = parseFrameJSON<CartView>(frame);
            if (snapshot) {
              cbRef.current.onCartChanged(snapshot);
              cartRefreshPending = false;
            }
          } else if (frame.event === "done" && cartRefreshPending) {
            cbRef.current.onCartChanged();
            cartRefreshPending = false;
          }
          handleFrame(aid, frame);
        }
        if (!receivedDone) {
          patch(aid, (m) => ({
            ...m,
            error: ctrl.signal.aborted ? "Response stopped before it finished." : "Connection interrupted before Genie finished responding.",
            tools: m.tools.map((t) => (t.status === "running" ? { ...t, status: "interrupted", summary: "Stream interrupted" } : t)),
          }));
        }
      } catch (e) {
        if (ctrl.signal.aborted || (e instanceof DOMException && e.name === "AbortError")) {
          patch(aid, (m) => ({
            ...m,
            error: "Response stopped before it finished.",
            tools: m.tools.map((t) => (t.status === "running" ? { ...t, status: "interrupted", summary: "Stopped" } : t)),
          }));
        } else {
          patch(aid, (m) => ({ ...m, error: getErrorMessage(e) }));
        }
      } finally {
        if (cartRefreshPending) cbRef.current.onCartChanged();
        patch(aid, (m) => ({
          ...m,
          streaming: false,
          tools: m.tools.map((t) => (t.status === "running" ? { ...t, status: "interrupted", summary: t.summary ?? "Stream interrupted" } : t)),
        }));
        setBusy(false);
        if (abortRef.current === ctrl) abortRef.current = null;
      }
    },
    [busy, handleFrame, patch],
  );

  const stop = useCallback(() => abortRef.current?.abort(), []);

  const reset = useCallback(() => {
    abortRef.current?.abort();
    convRef.current = null;
    setConversationId(null);
    setMessages([]);
    setHistoryError(null);
    setBusy(false);
  }, []);

  const load = useCallback(async (id: string) => {
    abortRef.current?.abort();
    setBusy(false);
    setLoadingHistory(true);
    setHistoryError(null);
    try {
      const conv = await api.getConversation(id);
      convRef.current = conv.id;
      setConversationId(conv.id);
      setMessages(
        conv.messages.map((m) => ({
          id: uid(m.role === "user" ? "u" : "a"),
          role: m.role,
          content: m.content,
          cards: [],
          tools: (m.tool_calls ?? []).map((t) => ({
            id: t.id,
            name: t.name,
            label: t.label,
            status: t.ok ? ("done" as const) : ("error" as const),
            summary: t.summary,
          })),
        })),
      );
    } catch (e) {
      setHistoryError(getErrorMessage(e));
    } finally {
      setLoadingHistory(false);
    }
  }, []);

  return { messages, conversationId, busy, loadingHistory, historyError, send, stop, reset, load };
}

export type ChatApi = ReturnType<typeof useChatStream>;
