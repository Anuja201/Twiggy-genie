# REST API

Base URL `http://localhost:8000`. JSON. Auth: `Authorization: Bearer <jwt>` unless marked public. Errors: `{"error":{"code","message","details?"}}` with proper status (401 auth, 404 not found / not yours, 409 conflict, 422 validation/business rule, 503 database).
Interactive docs: `/docs`.

| Method & path | Purpose |
|---|---|
| `GET /health`, `GET /health/ready` | liveness / readiness (DB check) — public |
| `POST /api/auth/signup`, `POST /api/auth/login` | create account / token — public |
| `POST /api/auth/logout` | revoke current token (204) |
| `GET /api/me`, `PUT /api/me/profile` | profile (name, city, diet, allergens, default_budget) |
| `GET/POST /api/me/addresses`, `PUT/DELETE /api/me/addresses/{id}` | delivery addresses |
| `POST /api/eval/token` | **public** evaluation contract `{diet,allergens,city,budget}` → `{token}`; fresh user per call; token also works on `/mcp` |
| `GET /api/restaurants?city&cuisine&diet&min_rating&max_price&max_eta_minutes&min_spice&max_spice&q&jain_only&limit` | search (safe dishes only, open restaurants only) |
| `GET /api/restaurants/{id}/menu` | menu with allergens/spice/prep/rating/availability |
| `GET /api/cart`, `POST /api/cart/items {dish_id,quantity,mode:add|set}`, `DELETE /api/cart/items/{dish_id}` | cart |
| `POST /api/orders/preview {budget?}` | create confirmation |
| `POST /api/orders {confirmation_id, high_value_ack?}` | place order (201) |
| `GET /api/orders`, `GET /api/orders/{id}`, `POST /api/orders/{id}/cancel` | history / tracking / cancel (PLACED, ACCEPTED only) |
| `GET /api/orders/{id}/events` | SSE `status` + `heartbeat`; ends at DELIVERED/CANCELLED |
| `POST /api/chat {conversation_id?, message}` | SSE: `conversation, token, tool_call, tool_result, cart, preview, order, error, done` |
| `GET /api/conversations`, `GET /api/conversations/{id}` | chat history |
| `/mcp` | Remote MCP (Streamable HTTP), see MCP_TOOLS.md |
