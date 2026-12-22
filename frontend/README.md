# Twiggy Genie frontend

Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS 3, Framer Motion, Lucide.

## Run

```bash
cp .env.example .env.local     # set NEXT_PUBLIC_API_URL to your FastAPI backend
npm install
npm run dev                    # http://localhost:3000
npm run typecheck
npm run build && npm start
```

## Environment

| Variable | Purpose |
| --- | --- |
| `NEXT_PUBLIC_API_URL` | Base URL of the backend, e.g. `http://localhost:8000`. |

This is the only variable. Everything prefixed `NEXT_PUBLIC_` is shipped to the browser, so never put secrets in it. `vercel.json` contains no secrets; set `NEXT_PUBLIC_API_URL` in the Vercel project settings.

The backend must allow your frontend origin via CORS (including the `Authorization` header).

## Structure

- `app/` routes: `/`, `/signup`, `/login`, `/genie`, `/profile`, `/cart`, `/checkout`, `/orders`, `/orders/[id]`
- `lib/api.ts` typed fetch wrapper (`ApiError`), all endpoints; `lib/sse.ts` SSE frame parser for fetch streams; `lib/auth.tsx` auth context
- `hooks/` `useCart`, `useChatStream`, `useConversations`, `useOrder`
- `components/{ui,chat,cart,restaurants,orders,layout}`
- `types/api.ts` API contract types

## Auth

The bearer token is stored in `localStorage` under `twiggy_token` and sent as `Authorization: Bearer <token>`. A 401 on an authenticated call clears the token and redirects to `/login`.

## Streaming

Chat (POST) and order tracking (GET with auth header) use `fetch` + `ReadableStream`, since `EventSource` cannot POST or set headers. Order tracking falls back to polling every 5 seconds if the stream drops.
