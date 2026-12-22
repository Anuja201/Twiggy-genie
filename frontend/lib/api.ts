import type {
  Address,
  AddressInput,
  ApiErrorBody,
  AuthResponse,
  CartView,
  ChatRequest,
  ConversationDetail,
  ConversationSummary,
  MenuResponse,
  Me,
  OrderPreview,
  OrderView,
  ProfileUpdate,
  RestaurantQuery,
  RestaurantSearchResponse,
  SignupRequest,
} from "@/types/api";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/+$/, "");
export const TOKEN_KEY = "twiggy_token";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token: string): void {
  try {
    window.localStorage.setItem(TOKEN_KEY, token);
  } catch {
    /* storage unavailable */
  }
}

export function clearToken(): void {
  try {
    window.localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* storage unavailable */
  }
}

export class ApiError extends Error {
  code: string;
  status: number;
  details?: Record<string, unknown>;

  constructor(status: number, code: string, message: string, details?: Record<string, unknown>) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export function getErrorMessage(e: unknown): string {
  if (e instanceof ApiError) return e.message;
  if (e instanceof Error) return e.message;
  return "Something went wrong. Try again.";
}

function handleUnauthorized(): void {
  clearToken();
  if (typeof window !== "undefined") {
    const p = window.location.pathname;
    if (p !== "/login" && p !== "/signup") window.location.assign("/login");
  }
}

interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "DELETE";
  body?: unknown;
  auth?: boolean; // default true
  signal?: AbortSignal;
  headers?: Record<string, string>;
}

async function toApiError(res: Response): Promise<ApiError> {
  let code = "http_error";
  let message = `Request failed (${res.status})`;
  let details: Record<string, unknown> | undefined;
  try {
    const parsed = (await res.json()) as Partial<ApiErrorBody>;
    if (parsed.error) {
      code = parsed.error.code || code;
      message = parsed.error.message || message;
      details = parsed.error.details;
    }
  } catch {
    /* non-JSON error body */
  }
  return new ApiError(res.status, code, message, details);
}

async function send(path: string, opts: RequestOptions): Promise<Response> {
  const auth = opts.auth !== false;
  const token = auth ? getToken() : null;
  const headers: Record<string, string> = { Accept: "application/json", ...(opts.headers ?? {}) };
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      method: opts.method ?? "GET",
      headers,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
      signal: opts.signal,
    });
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") throw e;
    throw new ApiError(0, "network_error", "Could not reach the server. Check your connection and try again.");
  }

  if (!res.ok) {
    if (res.status === 401 && token) handleUnauthorized();
    throw await toApiError(res);
  }
  return res;
}

async function request<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  const res = await send(path, opts);
  if (res.status === 204) return undefined as T;
  const text = await res.text();
  return (text ? JSON.parse(text) : undefined) as T;
}

/** Opens an SSE response (POST or GET) with the bearer header. Caller reads res.body with readSSE. */
export async function openStream(
  path: string,
  opts: { method?: "GET" | "POST"; body?: unknown; signal?: AbortSignal } = {},
): Promise<Response> {
  const res = await send(path, { ...opts, headers: { Accept: "text/event-stream" } });
  if (!res.body) throw new ApiError(res.status, "no_stream", "The server did not return a stream.");
  return res;
}

function qs(params: object): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== "") sp.set(k, String(v));
  }
  const s = sp.toString();
  return s ? `?${s}` : "";
}

export const api = {
  // auth
  signup: (body: SignupRequest) => request<AuthResponse>("/api/auth/signup", { method: "POST", body, auth: false }),
  login: (body: { email: string; password: string }) =>
    request<AuthResponse>("/api/auth/login", { method: "POST", body, auth: false }),
  logout: () => request<void>("/api/auth/logout", { method: "POST" }),

  // profile
  getMe: () => request<Me>("/api/me"),
  updateProfile: (body: ProfileUpdate) => request<Me>("/api/me/profile", { method: "PUT", body }),
  listAddresses: () => request<Address[]>("/api/me/addresses"),
  createAddress: (body: AddressInput) => request<Address>("/api/me/addresses", { method: "POST", body }),
  updateAddress: (id: string, body: AddressInput) =>
    request<Address>(`/api/me/addresses/${encodeURIComponent(id)}`, { method: "PUT", body }),
  deleteAddress: (id: string) => request<void>(`/api/me/addresses/${encodeURIComponent(id)}`, { method: "DELETE" }),

  // catalog
  searchRestaurants: (q: RestaurantQuery = {}) => request<RestaurantSearchResponse>(`/api/restaurants${qs(q)}`),
  getMenu: (restaurantId: string) => request<MenuResponse>(`/api/restaurants/${encodeURIComponent(restaurantId)}/menu`),

  // cart
  getCart: () => request<CartView>("/api/cart"),
  upsertCartItem: (dish_id: string, quantity: number, mode: "add" | "set" = "add") =>
    request<CartView>("/api/cart/items", { method: "POST", body: { dish_id, quantity, mode } }),
  removeCartItem: (dish_id: string) =>
    request<CartView>(`/api/cart/items/${encodeURIComponent(dish_id)}`, { method: "DELETE" }),

  // orders
  previewOrder: (budget?: number | null) =>
    request<OrderPreview>("/api/orders/preview", { method: "POST", body: { budget: budget ?? null } }),
  placeOrder: (confirmation_id: string, high_value_ack?: boolean) =>
    request<OrderView>("/api/orders", {
      method: "POST",
      body: high_value_ack ? { confirmation_id, high_value_ack: true } : { confirmation_id },
    }),
  listOrders: () => request<{ orders: OrderView[] }>("/api/orders"),
  getOrder: (id: string) => request<OrderView>(`/api/orders/${encodeURIComponent(id)}`),
  cancelOrder: (id: string, reason?: string) =>
    request<OrderView>(`/api/orders/${encodeURIComponent(id)}/cancel`, { method: "POST", body: reason ? { reason } : {} }),
  orderEventsPath: (id: string) => `/api/orders/${encodeURIComponent(id)}/events`,

  // chat
  chatPath: "/api/chat",
  listConversations: () => request<{ conversations: ConversationSummary[] }>("/api/conversations"),
  getConversation: (id: string) => request<ConversationDetail>(`/api/conversations/${encodeURIComponent(id)}`),
  chatBody: (body: ChatRequest) => body,
};
