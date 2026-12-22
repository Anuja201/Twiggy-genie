// Types mirror the backend API contract.

export type Diet = "veg" | "nonveg" | "jain" | "eggetarian";

export interface AuthUserBrief {
  id: string;
  email: string;
  name: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
  user: AuthUserBrief;
}

export interface AddressInput {
  label: string;
  line1: string;
  city: string;
  lat?: number | null;
  lng?: number | null;
  is_default?: boolean;
}

export interface Address {
  id: string;
  label: string;
  line1: string;
  city: string;
  lat: number | null;
  lng: number | null;
  is_default: boolean;
}

export interface SignupRequest {
  name: string;
  email: string;
  password: string;
  city: string;
  diet: Diet;
  allergens: string[];
  default_budget: number | null;
  address?: { label: string; line1: string; city: string; lat?: number | null; lng?: number | null };
}

export interface Me {
  id: string;
  email: string;
  name: string;
  city: string;
  diet: Diet;
  allergens: string[];
  default_budget: number | null;
}

export interface ProfileUpdate {
  name?: string;
  city?: string;
  diet?: Diet;
  allergens?: string[];
  default_budget?: number | null;
}

// ---- Catalog ----
export type VegType = "veg" | "egg" | "nonveg";

export interface DishCard {
  id: string;
  restaurant_id: string;
  name: string;
  price: number;
  veg_type: VegType;
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[] | null;
  prep_minutes: number;
  rating: number;
  is_available: boolean;
  eta_minutes: number | null;
  estimated_total_for_one: number | null;
}

export interface RestaurantInfo {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  rating: number;
  price_band: string;
  is_open: boolean;
  description: string | null;
  distance_km: number | null;
  eta_note: string;
}

export interface RestaurantCardData extends RestaurantInfo {
  eta_minutes: number | null;
  matching_dishes: DishCard[];
}

export interface RestaurantSearchResponse {
  restaurants: RestaurantCardData[];
  total_matches: number;
  notes: string[];
}

export interface MenuResponse {
  restaurant: RestaurantInfo;
  dishes: DishCard[];
  hidden_unsafe_count: number;
}

export interface RestaurantQuery {
  city?: string;
  cuisine?: string;
  min_rating?: number;
  max_price?: number;
  q?: string;
  max_eta_minutes?: number;
  limit?: number;
}

// ---- Cart ----
export interface Charge {
  code: string;
  label: string;
  amount: number;
}

export interface CartItem {
  dish_id: string;
  name: string;
  quantity: number;
  unit_price: number;
  line_total: number;
  spice_level: number;
  veg_type: string;
}

export interface CartIssue {
  dish_id: string;
  code: string;
  message: string;
}

export interface CartView {
  cart_id: string | null;
  restaurant: { id: string; name: string } | null;
  items: CartItem[];
  subtotal: number;
  charges: Charge[];
  total: number;
  budget: { limit: number | null; remaining: number | null; within_budget: boolean };
  requires_high_value_ack: boolean;
  high_value_threshold: number;
  eta_minutes: number | null;
  eta_note: string;
  issues: CartIssue[];
  version: number;
}

// ---- Orders ----
export type OrderStatus =
  | "PLACED"
  | "ACCEPTED"
  | "PREPARING"
  | "OUT_FOR_DELIVERY"
  | "DELIVERED"
  | "CANCELLED";

export interface OrderLine {
  dish_id: string;
  name: string;
  quantity: number;
  unit_price: number;
  line_total: number;
}

export interface DeliveryAddressBrief {
  label: string;
  line1: string;
  city: string;
}

export interface OrderPreview {
  confirmation_id: string;
  expires_at: string;
  restaurant: { id: string; name: string };
  items: OrderLine[];
  subtotal: number;
  charges: Charge[];
  total: number;
  delivery_address: DeliveryAddressBrief;
  eta_minutes: number;
  eta_note: string;
  requires_high_value_ack: boolean;
  high_value_threshold: number;
}

export interface OrderHistoryEntry {
  from_status: string | null;
  to_status: string;
  changed_at: string;
}

export interface OrderView {
  id: string;
  status: OrderStatus;
  restaurant: { id: string; name: string };
  items: OrderLine[];
  subtotal: number;
  charges: Charge[];
  total: number;
  eta_minutes: number;
  eta_note: string;
  placed_at: string;
  delivery_address: DeliveryAddressBrief;
  history: OrderHistoryEntry[];
  can_cancel: boolean;
}

export interface OrderStatusEvent {
  order_id: string;
  status: string;
  at: string;
}

// ---- Chat ----
export interface ConversationSummary {
  id: string;
  title: string;
  updated_at: string;
}

export interface StoredToolCall {
  id: string;
  name: string;
  label: string;
  ok: boolean;
  summary: string;
}

export interface StoredMessage {
  role: "user" | "assistant";
  content: string;
  tool_calls?: StoredToolCall[];
  created_at: string;
}

export interface ConversationDetail {
  id: string;
  title: string;
  messages: StoredMessage[];
}

export interface ChatRequest {
  conversation_id?: string | null;
  message: string;
}

export interface ToolCallEvent {
  id: string;
  name: string;
  label: string;
  arguments?: Record<string, unknown>;
}

export interface ToolResultEvent {
  id: string;
  name: string;
  ok: boolean;
  summary: string;
  cart_changed: boolean;
  data?: Record<string, unknown>;
}

// ---- Errors ----
export interface ApiErrorBody {
  error: { code: string; message: string; details?: Record<string, unknown> };
}
