# 🍽️ Twiggy Genie

### Your AI Food Companion — Discover, Decide & Order with Just a Conversation.

<p align="center">
  <strong>From food cravings to your next meal, all through natural conversation.</strong>
</p>

<p align="center">
  An AI-powered food discovery and ordering platform built with FastAPI, Next.js, PostgreSQL and the Model Context Protocol (MCP).
</p>

---

## 🚀 What is Twiggy Genie?

Twiggy Genie is a conversational food discovery and ordering application. Instead of navigating multiple filters and restaurant menus, customers can describe what they want in everyday language.

For example:

- "Find vegetarian food under ₹400."
- "I want something spicy for dinner."
- "Suggest restaurants in Pune."
- "Show me dishes without peanuts."
- "Add two paneer dishes to my cart."

Twiggy Genie interprets the request, discovers matching restaurants and dishes, and helps the customer move from recommendations to a reviewed order.

**The core idea:** AI makes food discovery conversational, while the backend remains responsible for important business rules and order validation.

## 🎯 The Problem

Traditional food ordering applications often require customers to browse many restaurants, apply filters manually, compare menus, and remember dietary restrictions.

Conversational AI can simplify this experience, but it also introduces risks:

- An assistant may overlook an allergy or dietary restriction.
- Recommendations may not respect the customer's budget.
- Untrusted restaurant descriptions may contain prompt-injection instructions.
- An assistant may claim an order was placed without valid customer approval.

## 💡 Our Solution

Twiggy Genie combines a conversational AI agent with a backend-controlled commerce system.

The AI interprets customer requests and helps discover relevant food. Backend services validate the important operations, including dietary filtering, pricing, user access, cart validation, and order confirmation.

This separation means that a conversational response alone cannot authorize an order.

## ✨ Key Features

### 🤖 Conversational AI Food Assistant

- Understands natural-language food requests.
- Recommends restaurants and matching dishes.
- Supports follow-up questions using conversation context.
- Handles food preferences, budget, and dietary requirements.
- Streams chat responses using Server-Sent Events (SSE).

### 🍕 Restaurant and Dish Discovery

- Search a supplied catalog of 120 restaurants and 3,000 dishes.
- Filter by city, cuisine, dietary preference, and price.
- Explore dish information such as spice level, ratings, and preparation time where available.
- Receive recommendations based on the customer's request.

### 🥗 Dietary and Allergen Awareness

- Vegetarian, egg, and non-vegetarian filtering.
- Jain-friendly dish identification.
- Allergen-aware recommendations.
- Budget validation.
- Cautious handling of unknown allergen information for customers with allergies.

### 🛒 Cart and Ordering

- Add dishes from the discovery experience.
- Review cart items, quantities, and prices.
- Preview an order before placing it.
- Track order status and cancel eligible orders.

### 🔐 Backend-Enforced Order Confirmation

The backend—not the AI's conversational promise—controls order placement.

The documented safeguards include:

- Explicit customer confirmation.
- Single-use, expiring confirmation identifiers.
- Cart-version validation.
- User-specific order isolation.
- Additional acknowledgement for orders above ₹2,000.

### 🔌 Model Context Protocol (MCP)

Twiggy Genie exposes commerce capabilities through an MCP server.

The same commerce tools can be accessed by the web application and compatible MCP clients, subject to the server's authentication requirements.

**One commerce backend. Multiple AI clients. Shared business rules.**

## 🧭 How It Works

1. **Ask:** The customer describes a craving or food requirement.
2. **Understand:** The AI interprets the request and relevant preferences.
3. **Discover:** The backend searches the restaurant and dish catalog.
4. **Recommend:** Matching restaurants and dishes are presented to the customer.
5. **Select:** The customer adds items to the cart.
6. **Preview:** The backend validates the proposed order.
7. **Confirm:** The customer explicitly approves the order.
8. **Place:** The backend revalidates and processes the order.

## 🛡️ Security by Design

| Security area        | Intended backend protection                            |
| -------------------- | ------------------------------------------------------ |
| Dietary restrictions | Validate recommendations against dish information      |
| Allergens            | Treat unknown allergen information cautiously          |
| Budget               | Apply budget constraints during discovery and ordering |
| User identity        | Derive identity from verified authentication           |
| Prompt injection     | Treat restaurant descriptions as untrusted input       |
| Order confirmation   | Require explicit customer approval                     |
| Confirmation reuse   | Use single-use, expiring confirmation identifiers      |
| High-value orders    | Require additional acknowledgement above ₹2,000        |

These protections are intended to keep critical decisions outside the language model. See [ARCHITECTURE.md](ARCHITECTURE.md) for the system design.

## 🏗️ Technology Stack

| Layer          | Technologies                             |
| -------------- | ---------------------------------------- |
| Frontend       | Next.js, React, TypeScript               |
| UI             | Tailwind CSS, Framer Motion, Lucide      |
| Backend        | Python, FastAPI, Pydantic                |
| Database       | PostgreSQL, Supabase                     |
| AI             | Configured LLM provider and tool calling |
| AI integration | Model Context Protocol (MCP)             |
| Authentication | JWT, Argon2id                            |
| Communication  | REST APIs, Server-Sent Events            |
| Migrations     | Alembic                                  |
| Testing        | Pytest                                   |
| Deployment     | Vercel and configured backend hosting    |

> Keep the AI provider and hosting details aligned with the actual production configuration. Do not publish credentials or private environment values.

## 📊 Dataset

Twiggy Genie uses a supplied restaurant and dish catalog.

| Dataset          | Records |
| ---------------- | ------: |
| Restaurants      |     120 |
| Dishes           |   3,000 |
| Customer intents |      40 |

The catalog includes restaurant information, cuisine, city, opening hours, ratings, dish prices, dietary types, allergens, spice levels, and preparation times.

The dataset importer is designed to support JSON or CSV input and idempotent upserts.

## 🧪 Testing and Verification

The following results were reported for the executed test suites:

| Test suite                |                   Result |
| ------------------------- | -----------------------: |
| Business rules            |                31 passed |
| MCP transport             |                 7 passed |
| Agent confirmation gating |                10 passed |
| **Total**                 | **48 passed, 1 skipped** |

The reported tests cover business-rule behavior, MCP communication, and order-confirmation gating.

### Verification limitations

The original verification did not execute the following:

- Full database integration tests.
- Complete SQLAlchemy/FastAPI integration suite.
- Alembic migration and dataset importer execution.
- Live LLM end-to-end evaluation.
- Full Next.js build and production deployment verification.

These are not represented as passing tests. Run them against the current repository before describing them as verified.

## 🖥️ Screenshots

Add screenshots captured from the current running application:

| Welcome screen                 | Restaurant recommendations             |
| ------------------------------ | -------------------------------------- |
| `docs/screenshots/welcome.png` | `docs/screenshots/recommendations.png` |

| Cart and ordering           | Order history                 |
| --------------------------- | ----------------------------- |
| `docs/screenshots/cart.png` | `docs/screenshots/orders.png` |

Replace these paths with actual committed image files. Do not leave placeholder screenshots in the final submission.

## ⚙️ Run Locally

### Prerequisites

- Python 3.11+
- Node.js and npm
- Docker Desktop
- Git
- A PostgreSQL database
- API credentials for the configured AI provider

### 1. Clone the repository

```bash
git clone https://github.com/Anuja201/Twiggy-genie.git
cd twiggy-genie
```

### 2. Configure environment variables

Create your local environment file from the example:

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**macOS/Linux**

```bash
cp .env.example .env
```

Configure the variables required by your actual application. Typical settings include:

```env
DATABASE_URL=your_postgresql_connection_string
JWT_SECRET_KEY=your_secure_secret
MCP_AUTH_REQUIRED=true
```

Also configure the AI provider credentials and other settings documented in `.env.example`.

Never commit `.env`, API keys, database passwords, or production secrets.

### 3. Start PostgreSQL

Start Docker Desktop, then run:

```bash
docker run -d --name twiggy-db ^
  -e POSTGRES_USER=twiggy ^
  -e POSTGRES_PASSWORD=twiggy ^
  -e POSTGRES_DB=twiggy ^
  -p 5432:5432 ^
  postgres:16-alpine
```

If the container already exists:

```bash
docker start twiggy-db
```

Make sure `DATABASE_URL` points to the database you intend to use.

### 4. Create and activate the Python environment

From the repository root:

```bash
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\activate
```

Install backend dependencies:

```bash
pip install -r backend/requirements-dev.txt
```

### 5. Run migrations and import the catalog

```bash
cd backend
alembic upgrade head
python ../scripts/import_dataset.py
```

The supplied catalog is expected to contain 120 restaurants and 3,000 dishes.

### 6. Start the backend

From the `backend` directory:

```bash
uvicorn app.main:app --reload --port 8000
```

Useful local endpoints:

| Service           | URL                          |
| ----------------- | ---------------------------- |
| Backend           | `http://localhost:8000`      |
| API documentation | `http://localhost:8000/docs` |
| MCP endpoint      | `http://localhost:8000/mcp`  |

### 7. Start the frontend

Open a second terminal. From the repository root:

```bash
cd frontend
npm install
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Start the frontend:

```bash
npm run dev
```

Open **http://localhost:3000**.

### Windows startup order after initial setup

Every time you restart local development:

**Terminal 1 — Docker and PostgreSQL**

```bash
docker start twiggy-db
```

**Terminal 2 — Backend**

```bat
cd /d D:\Anuja\Projects\twiggy-genie
.venv\Scripts\activate
cd backend
uvicorn app.main:app --reload --port 8000
```

**Terminal 3 — Frontend**

```bat
cd /d D:\Anuja\Projects\twiggy-genie\frontend
npm run dev
```

Then open `http://localhost:3000`.

## 🔌 MCP Tools

Twiggy Genie exposes eight commerce tools:

| Tool                 | Purpose                             |
| -------------------- | ----------------------------------- |
| `search_restaurants` | Discover matching restaurants       |
| `get_menu`           | Retrieve restaurant menus           |
| `add_to_cart`        | Add dishes to the cart              |
| `view_cart`          | View the current cart               |
| `preview_order`      | Validate and preview an order       |
| `place_order`        | Place an explicitly confirmed order |
| `track_order`        | Check order progress                |
| `cancel_order`       | Cancel eligible orders              |

All tools are intended to use the shared commerce service layer and backend security rules.

See [docs/MCP_TOOLS.md](docs/MCP_TOOLS.md) for detailed schemas and usage, if that file is present in the repository.

## 📁 Project Structure

```text
twiggy-genie/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── agents/
│   │   ├── commerce/
│   │   ├── core/
│   │   ├── mcp/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── security/
│   │   └── services/
│   ├── migrations/
│   └── tests/
├── frontend/
│   ├── app/
│   ├── components/
│   ├── hooks/
│   ├── lib/
│   └── types/
├── dataset/
│   ├── restaurants/
│   ├── dishes/
│   └── intents/
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API.md
│   ├── MCP_TOOLS.md
│   ├── SECURITY.md
│   └── EVALUATION.md
├── scripts/
├── docker-compose.yml
├── .env.example
└── README.md
```

The tree is illustrative. Update it if the actual repository structure differs.

## 📌 Feature Status

Update this table against the current deployed application before submission.

| Feature                             | Status                                |
| ----------------------------------- | ------------------------------------- |
| Conversational food discovery       | Verify in deployed app                |
| Restaurant and dish recommendations | Verify in deployed app                |
| Dietary and budget filtering        | Verify with test requests             |
| Cart management                     | Verify in deployed app                |
| Order preview and confirmation      | Verify end to end                     |
| Order tracking and cancellation     | Verify end to end                     |
| MCP tools                           | Verify using an MCP client            |
| Live LLM evaluation                 | Not verified in the reported test run |
| Automated browser testing           | Not verified in the reported test run |

## 🧠 AI Usage Log

AI tools were used as development assistance for tasks such as:

- Exploring implementation approaches and architecture.
- Understanding errors and debugging issues.
- Improving documentation and code readability.
- Reviewing test cases and identifying edge cases.
- Supporting development of conversational AI workflows.

The application’s AI assistant handles natural-language interpretation and recommendations. Backend code remains responsible for enforcing critical business rules.

Update this section to name the AI tools you actually used and describe their contributions accurately.

## 🔮 Future Improvements

- MCP OAuth 2.1 authentication.
- Real-time restaurant and dish availability.
- Distance and ETA calculation using maps.
- Payment gateway integration.
- Multi-restaurant carts.
- More advanced restaurant personalization.
- Automated end-to-end browser testing.
- Real-time order notifications.

## 👩‍💻 Project Vision

Twiggy Genie explores how conversational AI and the Model Context Protocol can create a more intuitive food discovery and ordering experience.

Three principles guide the project:

1. **Natural interaction:** Customers should be able to describe what they want instead of navigating complicated filters.
2. **Shared AI capabilities:** The same commerce tools should work across compatible MCP assistants.
3. **Backend-enforced trust:** Important security and ordering decisions must remain under backend control.

<p align="center">
  <strong>Made with ❤️ and a love for food.</strong><br/>
  <strong>Twiggy Genie — Your cravings, one conversation away.</strong>
</p>
