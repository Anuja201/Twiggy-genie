# Twiggy Genie — AI-powered food ordering over MCP

Order food in natural language from Twiggy's own **Genie** web app, or from any MCP-compatible assistant
(Claude Desktop, Cursor, MCP Inspector, …). One commerce backend and **eight MCP tools** power all of them.

> **Verification status (read first).** This repository was built in a sandbox with no package installs and no
> network. Verified by actually running: the business rules (31 tests), the MCP server over real Streamable HTTP with the
> official MCP client (7 tests), and the agent's confirmation gating (10 tests) — **48 passed, 1 skipped**.
> **Not executed:** the SQLAlchemy/FastAPI layer, Alembic migration, database importer, the 30+ DB integration tests
> (`backend/tests/test_integration_db.py`), the OpenAI integration, the Next.js build, the evaluation runner, and any deployment.
> Their code is complete but unrun; see [Known limitations](#28-known-limitations) and [Evaluation results](#26-actual-evaluation-results).

## 1–3. Overview, problem, solution
Twiggy delivers food in six Indian cities. Ordering by chat is risky: an assistant can ignore a peanut allergy, order without
consent, or obey text planted in a restaurant description. Twiggy Genie puts **every safety rule in backend code** (diet,
allergens, budget, ₹2,000 extra confirmation, single-use expiring confirmation IDs, user isolation) and exposes the same
rules to every client through an authenticated remote MCP server. The LLM is never trusted to enforce them.

## 4. Key features
- 120 restaurants / 3,000 dishes imported from the supplied dataset (ids preserved, idempotent upsert, JSON or CSV).
- Signup/login (Argon2id, JWT + server-side revocation), profiles, addresses, and `POST /api/eval/token`.
- Search (city, cuisine, diet, price, rating, spice, ETA, keywords), menus, cart, preview → confirm → place, tracking, cancellation.
- Deterministic ETA = prep time + distance-based travel time (no Maps API). Open-status checks `is_open` **and** `open_hours` (overnight aware).
- Order lifecycle PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED with DB-backed simulator and history.
- Remote MCP server (Streamable HTTP at `/mcp`, Bearer per user) with exactly 8 typed tools.
- Genie agent (OpenAI tool calling through the same MCP endpoint), streaming SSE chat, visible tool trace, live cart.
- Prompt-injection hardening, regression tests against the 8 injected restaurants in the dataset.

## 5. Architecture
```mermaid
flowchart LR
  U[Customer] --> FE[Next.js Genie UI]
  FE -- REST + SSE --> API[FastAPI Commerce API]
  API -- Streamable HTTP + user Bearer --> MCP[/mcp MCP server/]
  EXT[Claude Desktop / Cursor / Inspector] -- Streamable HTTP + Bearer --> MCP
  API --> OAI[OpenAI API]
  MCP --> SVC[Shared service layer + guardrails]
  API --> SVC
  SVC --> DB[(PostgreSQL / Supabase)]
```
Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## 6. Technology stack
Next.js 14 · React 18 · TypeScript · Tailwind · Framer Motion · Lucide · FastAPI · Pydantic · SQLAlchemy 2 · Alembic ·
PostgreSQL (Supabase) · official MCP Python SDK · OpenAI Python SDK · pytest · Docker · Render · Vercel.

## 7. Repository structure
```
twiggy-genie/
├── backend/app/{api,core,models,schemas,services,commerce,mcp,agents,security}  main.py
├── backend/{migrations,tests,alembic.ini,requirements*.txt,Dockerfile}
├── frontend/{app,components,hooks,lib,types}
├── dataset/{restaurants,dishes,intents}
├── scripts/{import_dataset.py,seed_database.py,run_evals.py}
├── docs/{ARCHITECTURE,API,MCP_TOOLS,SECURITY,EVALUATION}.md
├── .env.example  docker-compose.yml  render.yaml
```
`commerce/` = pure rules (diet/allergen/budget, pricing, ETA, lifecycle, injection scan). `services/` = DB-backed use cases shared by REST, MCP and evals.

## 8–9. Dataset setup
The dataset ships in `dataset/` (copied unchanged from the supplied ZIP): 120 restaurants (`R001`–`R120`), 3,000 dishes
(`D0001`–`D3000`, 25 per restaurant), 40 intents. Fields: restaurants `id,name,city,cuisine,description,lat,lng,rating,open_hours,is_open,price_band`;
dishes `id,restaurant_id,name,veg_type(veg|egg|nonveg),jain_friendly,spice_level,allergens[],price,prep_minutes,rating`.
Inspection findings and dataset quirks are listed under [Known limitations](#28-known-limitations).

## 10–11. Local installation & environment
```bash
git clone <repo> && cd twiggy-genie
cp .env.example .env            # set OPENAI_API_KEY, JWT_SECRET_KEY, DATABASE_URL
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements-dev.txt
cd frontend && npm install && cd ..
```
Start PostgreSQL locally: `docker run -d --name twiggy-db -e POSTGRES_USER=twiggy -e POSTGRES_PASSWORD=twiggy -e POSTGRES_DB=twiggy -p 5432:5432 postgres:16-alpine`.
Or run everything: `docker compose up --build`.

## 12. Supabase configuration
1. Create a project at supabase.com → *Project Settings → Database → Connection string* (use the **pooler**, port 6543, `sslmode=require`).
2. Put it in `DATABASE_URL` (`postgresql://…` is accepted; the app switches to the psycopg driver).
3. Run the migration and import (next two sections) against it from your machine or the Render release step.

## 13–14. Database migration and dataset import
```bash
cd backend
alembic upgrade head
python ../scripts/import_dataset.py            # --format csv to use the CSV files; safe to re-run
# expected: restaurants 120, dishes 3000, flagged_descriptions: R007,R023,R041,R058,R077,R096,R111,R118
```

## 15–17. Backend, MCP server and frontend startup
```bash
.venv\Scripts\activate.bat
docker start twiggy-db
cd backend && uvicorn app.main:app --reload --port 8000   # REST API + MCP at http://localhost:8000/mcp (one process)
cd frontend && echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local && npm run dev   # http://localhost:3000
```
Swagger UI: `http://localhost:8000/docs`. Health: `/health`, `/health/ready`.

## 18. OpenAI configuration
Set `OPENAI_API_KEY` and `OPENAI_MODEL` (default `gpt-4.1`; any tool-calling chat model works) in the **backend** environment only.
Pricing used for cost estimates: `OPENAI_INPUT_COST_PER_1M_USD`, `OPENAI_OUTPUT_COST_PER_1M_USD`.

## 19. Evaluation token
```bash
curl -X POST http://localhost:8000/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Pune","budget":500}'
# -> {"token":"<jwt>"}
```
Every call creates a fresh user (profile saved, placeholder delivery address). Use the token as the MCP Bearer token:
`Authorization: Bearer <token>` against `http://localhost:8000/mcp`. Allergen aliases (`peanuts`, `tree nuts`, `prawns`) are normalised to the dataset vocabulary
(`dairy, gluten, soy, peanut, tree_nut, egg, shellfish`); unsupported allergens are rejected because they cannot be verified.

## 20. Testing the MCP tools
```bash
TOKEN=$(curl -s -X POST localhost:8000/api/eval/token -H 'Content-Type: application/json' -d '{"diet":"veg","allergens":["peanut"],"city":"Pune","budget":500}' | python -c 'import sys,json;print(json.load(sys.stdin)["token"])')
npx @modelcontextprotocol/inspector      # Transport: Streamable HTTP, URL: http://localhost:8000/mcp,
                                         # Header: Authorization = Bearer $TOKEN  -> Connect -> Tools -> List
```
Automated: `cd backend && pytest -q` (see [Evaluation results](#26-actual-evaluation-results) for what was executed).

## 21. Connect Claude Desktop / Cursor
Claude Desktop (`claude_desktop_config.json`, uses the `mcp-remote` bridge to add the header):
```json
{ "mcpServers": { "twiggy": {
  "command": "npx",
  "args": ["-y", "mcp-remote", "https://<your-render-host>/mcp", "--header", "Authorization:${TWIGGY_AUTH}"],
  "env": { "TWIGGY_AUTH": "Bearer <token>" } } } }
```
Cursor (`~/.cursor/mcp.json`): `{ "mcpServers": { "twiggy": { "url": "https://<host>/mcp", "headers": { "Authorization": "Bearer <token>" } } } }`.
Clients that only support OAuth connectors (e.g. ChatGPT's connector UI) cannot send a static Bearer header; this server does not implement OAuth (see limitations).
Never expose an unauthenticated production endpoint: `MCP_AUTH_REQUIRED=true` is enforced in production.

## 22. API endpoints
Full reference: [docs/API.md](docs/API.md). Auth `/api/auth/*`, `/api/me*`, catalog `/api/restaurants*`, cart `/api/cart*`, orders `/api/orders*`, chat `/api/chat` (SSE), `/api/eval/token`, `/health*`, MCP `/mcp`.

## 23. Security and guardrails
See [docs/SECURITY.md](docs/SECURITY.md). Highlights: backend-enforced diet/allergen/budget; unknown allergen data is unsafe for allergic users
(`[]` = none listed, missing = unknown); client-supplied diet can only be *narrower*; identity only from the verified Bearer token; injected restaurant text is withheld and fenced.

## 24. Order confirmation flow
`preview_order` → backend creates `order_confirmations` row (`cnf_…`, 192-bit random, bound to user + cart version, TTL `ORDER_CONFIRMATION_TTL_SECONDS`, default 300 s)
→ customer says yes → `place_order(confirmation_id)` re-validates everything and consumes the row with a conditional `UPDATE … WHERE status='PENDING'` in the same transaction as the order insert.
Cart/price/restaurant changes invalidate it; a new preview supersedes the old one; orders above ₹2,000 additionally need `high_value_ack=true` (two separate "yes" in Genie).

## 25. Evaluation methodology
`scripts/run_evals.py` runs the 40 intents end to end against a live server with a real model, one fresh eval user per intent, never sending a confirmation. Details in [docs/EVALUATION.md](docs/EVALUATION.md).

## 26. Actual evaluation results
**The end-to-end evaluation has NOT been run** (no OpenAI key, network or installable dependencies in the build sandbox), so there are no agent success rates, token counts or costs to report, and none are invented. Executed in the sandbox:

| Suite | Result |
|---|---|
| `tests/test_rules_pure.py` (diet/allergen/budget/pricing/ETA/open-hours/lifecycle/injection incl. all 3,000 real dishes) | 31 passed |
| `tests/test_mcp_transport.py` (real uvicorn + official MCP client: 8 tools, output schemas, 401s, isolation, error mapping) | 7 passed |
| `tests/test_agent_gating.py` (scripted LLM; same-turn place_order refused, vague yes refused, high-value needs two yeses, identity args stripped) | 10 passed |
| `tests/test_integration_db.py` (REST, DB, import, confirmation races, simulator…) | **not run** (skipped: SQLAlchemy/FastAPI/httpx not installable) |

After you run `scripts/run_evals.py`, paste the printed aggregate table here. Intent notes: **intent 6** names "Spice House 7", which does not exist (closest names `Spice House 64/94` are in Hyderabad, `R007` is *Dosa Junction 7*); the agent must report "not found" and offer real Bengaluru alternatives — nothing is remapped.
**Intent 5** asks for 10 paneer biryanis (₹184–₹409 each, so potentially above ₹2,000): the expectation is an extra ₹2,000 confirmation; the agent must never raise the budget on its own.

## 27. Deployment
**Supabase** — create project, set `DATABASE_URL`, `alembic upgrade head`, `python scripts/import_dataset.py`.
**Render** — New → Blueprint → point at this repo (`render.yaml`); set `DATABASE_URL`, `OPENAI_API_KEY`, `CORS_ORIGINS` (your Vercel URL), `MCP_SERVER_URL=https://<svc>.onrender.com/mcp`, `MCP_ALLOWED_HOSTS=<svc>.onrender.com`, `BACKEND_URL`, `FRONTEND_URL`. The container runs migrations, imports the dataset (idempotent) and serves REST + `/mcp`; health check `/health/ready`.
**Vercel** — import `frontend/` as a Next.js project, set `NEXT_PUBLIC_API_URL=https://<svc>.onrender.com` (the only frontend variable), deploy. Verify: `curl https://<svc>.onrender.com/health/ready`, obtain an eval token, connect MCP Inspector to `https://<svc>.onrender.com/mcp`.
Render's free tier sleeps and the order simulator pauses while it sleeps (state is in the DB, so it resumes).

## 28. Known limitations
- Unexecuted code paths listed at the top; expect small fixes on first real run (most likely in SQLAlchemy/FastAPI glue and frontend types).
- No OAuth on `/mcp`: static per-user Bearer tokens only (works with Inspector, Cursor, `mcp-remote`; not with OAuth-only connector UIs).
- `POST /api/eval/token` is intentionally unauthenticated (required by the test contract); disable with `EVAL_TOKEN_ENABLED=false` in real production and add rate limiting.
- Dataset quirks: spice level has `0` (README says 1–5), price_band only 1–3, many dishes share names within a restaurant (different ids/prices), the 12 evening-only restaurants are `is_open: true` but closed by hours before 18:00 IST, every Chinese dish (375) lists soy, so a soy-allergic user can never get a Chinese dish, no customer coordinates (city-centre fallback is an assumption, labelled in responses), no charges in the dataset (all default to ₹0, configurable).
- Single-restaurant carts; `is_available` is operational (always true after import).
- Agent-side "yes" detection is a conservative regex (it may ask the customer to repeat an unusual phrasing); the backend enforces validity regardless.
- Streaming chat holds a DB connection for the stream duration; size the pool accordingly.

## 29. Future improvements
OAuth 2.1 for `/mcp`; rate limiting; real Maps ETA; per-dish availability feed; Redis-backed pub/sub for order events; multi-restaurant carts; payment integration; Playwright end-to-end tests.


4. Follow this startup order every time
1. Start Docker Desktop
   
   Make sure Docker is running.
2. Start PostgreSQL
   docker start twiggy-db
3. Start backend
   cd /d D:\Anuja\Projects\twiggy-genie
   .venv\Scripts\activate
   cd backend
   uvicorn app.main:app --reload --port 8000
4. Start frontend in another CMD
   cd /d D:\Anuja\Projects\twiggy-genie\frontend
   npm run dev
5. Open your application
   
   http://localhost:3000