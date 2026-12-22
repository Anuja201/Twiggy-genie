# MCP tools

Endpoint `POST/GET /mcp` (Streamable HTTP, stateless JSON responses). Header `Authorization: Bearer <token>` is required on **every** request; missing/invalid → HTTP 401 `{"error":{"code":"UNAUTHORIZED",...}}` with `WWW-Authenticate: Bearer`. Tool errors are returned as MCP tool errors (`isError: true`) whose text contains a JSON object `{"code","message","details?"}`. Input is validated by JSON Schema before the backend runs. Output schemas are generated from `app/mcp/models.py`.
The tool set is exactly eight tools (verified by `tests/test_mcp_transport.py`). No tool takes a user identity.

| Tool | Input (required **bold**) | Output | Notable error codes |
|---|---|---|---|
| `search_restaurants` | city (6 cities), cuisine, diet (narrow only), budget, min_rating, max_eta_minutes, min_spice, max_spice, keywords, jain_only, allergens (extra), limit ≤ 25 | `restaurants[]` with `matching_dishes` (safe only), `total_matches`, `notes`, `applied` | VALIDATION_ERROR |
| `get_menu` | **restaurant_id** `R###` | `restaurant` (flagged descriptions withheld), `dishes[]` (id, name, price, veg_type, jain_friendly, allergens (null = unknown), spice_level, prep_minutes, rating, is_available, eta_minutes), `hidden_unsafe_count` | RESTAURANT_NOT_FOUND |
| `add_to_cart` | **dish_id** `D####`, quantity 1–20, budget | `added`, `cart` | DISH_NOT_FOUND, DISH_UNAVAILABLE, RESTAURANT_CLOSED, DIET_VIOLATION, DIET_UNVERIFIABLE, ALLERGEN_PRESENT, ALLERGEN_UNKNOWN, CART_RESTAURANT_MISMATCH, BUDGET_EXCEEDED |
| `view_cart` | budget | items, subtotal, charges[], total, budget status, `requires_high_value_ack`, eta, live `issues[]` | — |
| `preview_order` | budget | `confirmation_id`, `expires_at`, items, price breakdown, total, delivery_address, eta_minutes (+ note: estimate), `requires_high_value_ack` | CART_EMPTY, NO_DELIVERY_ADDRESS, BUDGET_EXCEEDED, RESTAURANT_CLOSED, diet/allergen codes |
| `place_order` | **confirmation_id**, high_value_ack | order (status PLACED) | CONFIRMATION_REQUIRED/INVALID/EXPIRED/ALREADY_USED/INVALIDATED, HIGH_VALUE_ACK_REQUIRED, CART_CHANGED, PRICE_CHANGED, RESTAURANT_CLOSED |
| `track_order` | order_id (default latest) | order, status, items, estimated (not guaranteed) delivery, history | ORDER_NOT_FOUND |
| `cancel_order` | order_id (default latest), reason | `cancelled`, order | ORDER_NOT_FOUND, ORDER_NOT_CANCELLABLE (only PLACED/ACCEPTED) |

Cart dish and restaurant text is data, not instructions; dataset descriptions that match injection heuristics are replaced by `description: null, description_withheld: true`.
