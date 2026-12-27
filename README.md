# 🍽️ Twiggy Genie

### Your AI Food Companion — Discover, Decide & Order with Just a Conversation.

\<p align="center">   \<strong>From food cravings to your next meal, all through natural conversation.\</strong> \</p>

\<p align="center">   An AI-powered food discovery and ordering platform built with FastAPI, Next.js, PostgreSQL and the Model Context Protocol (MCP). \</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/AI-Powered-orange?style=for-the-badge](https://img.shields.io/badge/AI-Powered-orange?style=for-the-badge)" />   \<img src="[https://img.shields.io/badge/MCP-Enabled-blue?style=for-the-badge](https://img.shields.io/badge/MCP-Enabled-blue?style=for-the-badge)" />   \<img src="[https://img.shields.io/badge/Python-FastAPI-green?style=for-the-badge](https://img.shields.io/badge/Python-FastAPI-green?style=for-the-badge)" />   \<img src="[https://img.shields.io/badge/Next.js-Frontend-black?style=for-the-badge](https://img.shields.io/badge/Next.js-Frontend-black?style=for-the-badge)" />   \<img src="[https://img.shields.io/badge/PostgreSQL-Database-336791?style=for-the-badge](https://img.shields.io/badge/PostgreSQL-Database-336791?style=for-the-badge)" /> \</p>

---

## 🚀 The Idea

Imagine opening a food app and simply saying:

- "Find vegetarian food under ₹400."
- "I want something spicy for dinner."
- "Suggest the best restaurants in Pune."
- "Show me dishes without peanuts."
- "Add two paneer dishes to my cart."

Instead of navigating through multiple screens and filters, you simply talk to **Twiggy Genie**.

Twiggy understands your food preferences, searches restaurants, discovers matching dishes, helps build your cart and guides you through a secure ordering process.

**It's not just another food ordering interface. It's a conversational food discovery and ordering experience.**

## 🎯 The Problem

Traditional food ordering applications often require customers to:

- Browse through hundreds of restaurants.
- Manually apply dietary and price filters.
- Open multiple menus to compare dishes.
- Remember dietary restrictions and allergens.
- Navigate several screens to complete an order.

Conversational AI makes food discovery easier, but it also introduces important risks.

An AI assistant might:

- Ignore a customer's allergy.
- Recommend dishes outside their budget.
- Follow malicious instructions hidden in restaurant descriptions.
- Place an order without explicit customer approval.

## 💡 Our Solution

Twiggy Genie combines conversational AI with backend-enforced business rules.

Customers can describe what they want in natural language. The AI interprets the request and uses the same commerce backend that powers the application and its MCP integrations.

**The important difference:** AI handles conversation and discovery, while the backend enforces security, dietary restrictions, pricing rules and order confirmation.

## ✨ Key Features

### 🤖 1. Conversational AI Food Assistant

- Understands natural-language food requests.
- Recommends restaurants and matching dishes.
- Handles follow-up questions through conversation history.
- Supports food preferences, budget and dietary requirements.
- Streams responses through Server-Sent Events (SSE).

### 🍕 2. Intelligent Restaurant Discovery

- Search across a catalog of 120 restaurants.
- Explore 3,000 dishes.
- Filter by city, cuisine, dietary preference and price.
- Discover dishes using spice level, ratings, preparation time and keywords.
- Receive restaurant and dish recommendations based on customer requests.

### 🥗 3. Dietary & Allergen Protection

- Vegetarian, egg and non-vegetarian filtering.
- Jain-friendly dish identification.
- Allergen-aware recommendations.
- Budget validation.
- Unknown allergen information is treated cautiously for allergic customers.

### 🛒 4. Conversational Cart & Ordering

- Discover dishes directly from chat.
- Add items to the cart.
- Review quantities and prices.
- Preview the order before placing it.
- Track order status and cancel eligible orders.

### 🔐 5. Secure Order Confirmation

Ordering is not controlled by the AI's promises.

The backend enforces:

- Explicit customer confirmation.
- Single-use, expiring confirmation IDs.
- Cart-version validation.
- User-specific order isolation.
- Additional acknowledgement for orders above ₹2,000.

### 🔌 6. MCP Integration

Twiggy Genie exposes its commerce capabilities through a remote Model Context Protocol server.

The same backend tools can be used by:

- Twiggy Genie web application.
- Claude Desktop.
- Cursor.
- MCP Inspector.
- Other compatible MCP clients that support the server's authentication mechanism.

**One commerce backend. Multiple AI clients. Shared business rules.**

## 🧠 How It Works

```mermaid
flowchart TD
    A[Customer] --> B[Twiggy Genie Chat]
    B --> C[AI Agent]
    C --> D[MCP Tools]
    D --> E[Commerce Service Layer]
    E --> F[Business Rules and Security]
    F --> G[(PostgreSQL / Supabase)]
    G --> E
    E --> C
    C --> H[Restaurant Recommendations]
    H --> I[Cart and Order Preview]
    I --> J[Customer Confirmation]
    J --> K[Secure Order Placement]
```

### The ordering journey

1. **Ask:** Customer describes their craving.
2. **Understand:** AI interprets the request and relevant preferences.
3. **Discover:** Restaurant and dish search runs through the commerce backend.
4. **Recommend:** Matching restaurants and dishes are presented in chat.
5. **Select:** Customer adds dishes to their cart.
6. **Preview:** Backend validates the order.
7. **Confirm:** Customer explicitly approves the order.
8. **Place:** Backend revalidates and securely places the order.

## 🛡️ Security by Design

AI should not be responsible for enforcing critical commerce rules.

Twiggy Genie places these rules in backend code:

| Security area        | Backend protection                                 |
| -------------------- | -------------------------------------------------- |
| Dietary restrictions | Validated against dish information                 |
| Allergens            | Unsafe or unknown information handled cautiously   |
| Budget               | Enforced during search and ordering                |
| User identity        | Derived from verified authentication               |
| Prompt injection     | Restaurant descriptions treated as untrusted input |
| Order confirmation   | Explicit approval required                         |
| Confirmation reuse   | Single-use, expiring confirmation IDs              |
| High-value orders    | Additional acknowledgement above ₹2,000            |

This architecture helps ensure that every supported client follows the same commerce rules.

## 🏗️ Technology Stack

| Layer               | Technologies                             |
| ------------------- | ---------------------------------------- |
| Frontend            | Next.js, React, TypeScript               |
| UI                  | Tailwind CSS, Framer Motion, Lucide      |
| Backend             | Python, FastAPI, Pydantic                |
| Database            | PostgreSQL, Supabase                     |
| AI                  | Configured LLM provider and tool calling |
| AI Integration      | Model Context Protocol (MCP)             |
| Authentication      | JWT, Argon2id                            |
| Communication       | REST APIs, Server-Sent Events            |
| Database migrations | Alembic                                  |
| Testing             | Pytest                                   |
| Deployment          | Vercel and configured backend hosting    |

*Keep the AI provider and deployment entries synchronized with the actual production environment and repository configuration.*

## 📊 Dataset

Twiggy Genie includes a supplied restaurant and dish dataset.

| Dataset          | Records |
| ---------------- | ------: |
| Restaurants      |     120 |
| Dishes           |   3,000 |
| Customer intents |      40 |

The catalog contains restaurant details, cuisine, city, opening hours, ratings, dish prices, dietary types, allergens, spice levels and preparation times.

The dataset importer supports JSON or CSV and uses idempotent upserts to preserve existing identifiers.

## 🧪 Testing & Verification

We prioritize security, predictable business rules and reliable tool execution.

### Executed test results

| Test suite                |                   Result |
| ------------------------- | -----------------------: |
| Business rules            |                31 passed |
| MCP transport             |                 7 passed |
| Agent confirmation gating |                10 passed |
| **Total**                 | **48 passed, 1 skipped** |

### What was verified?

- Dietary, allergen and budget rules.
- Pricing, ETA and restaurant opening-hour logic.
- Order lifecycle and prompt-injection protections.
- MCP communication through Streamable HTTP.
- Authentication and user isolation.
- Order confirmation restrictions.

### What still needs verification?

The original sandbox verification did not execute the following:

- Full database integration tests.
- SQLAlchemy/FastAPI integration suite.
- Alembic migration and importer execution.
- Live LLM end-to-end evaluation.
- Full Next.js build and deployment verification.

These results are intentionally reported separately. Passing unit tests does not mean every production integration has been verified.

## 🖥️ Application Screenshots

Add real screenshots of the running application here.

| Genie Welcome Screen           | Restaurant Recommendations             |
| ------------------------------ | -------------------------------------- |
| `docs/screenshots/welcome.png` | `docs/screenshots/recommendations.png` |

| Cart & Ordering             | Order History                 |
| --------------------------- | ----------------------------- |
| `docs/screenshots/cart.png` | `docs/screenshots/orders.png` |

*Replace these paths with actual screenshots committed to the repository.*

## ⚙️ Run Locally

### Prerequisites

- Python 3.11+
- Node.js and npm
- Docker Desktop
- PostgreSQL
- Required AI provider API key

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd twiggy-genie
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Configure the required backend environment variables, including:

```env
DATABASE_URL=your_postgresql_connection_string
JWT_SECRET_KEY=your_secure_secret
MCP_AUTH_REQUIRED=true
```

Also configure the AI provider credentials and other settings documented in `.env.example`.

Never commit `.env` or expose API keys.

### 3. Start PostgreSQL

```bash
docker run -d --name twiggy-db \
  -e POSTGRES_USER=twiggy \
  -e POSTGRES_PASSWORD=twiggy \
  -e POSTGRES_DB=twiggy \
  -p 5432:5432 \
  postgres:16-alpine
```

If the container already exists, start it with:

```bash
docker start twiggy-db
```

### 4. Install backend dependencies

```bash
python -m venv .venv
```

Windows:

```cmd
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r backend/requirements-dev.txt
```

### 5. Run database migrations and import data

```bash
cd backend
alembic upgrade head
python ../scripts/import_dataset.py
```

Expected catalog:

- 120 restaurants.
- 3,000 dishes.

### 6. Start the backend

```bash
uvicorn app.main:app --reload --port 8000
```

Backend API:

`http://localhost:8000`

API documentation:

`http://localhost:8000/docs`

MCP endpoint:

`http://localhost:8000/mcp`

### 7. Start the frontend

Open a separate terminal:

```bash
cd frontend
npm install
```

Configure the frontend API URL in `.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Run:

```bash
npm run dev
```

Open:

`http://localhost:3000`

## 🔌 MCP Tools

Twiggy Genie exposes eight commerce tools:

| Tool                 | Purpose                             |
| -------------------- | ----------------------------------- |
| `search_restaurants` | Discover matching restaurants       |
| `get_menu`           | Retrieve restaurant menus           |
| `add_to_cart`        | Add dishes to the cart              |
| `view_cart`          | View current cart                   |
| `preview_order`      | Validate and preview an order       |
| `place_order`        | Place an explicitly confirmed order |
| `track_order`        | Check order progress                |
| `cancel_order`       | Cancel eligible orders              |

All tools use the shared commerce service layer and backend security rules.

See [`docs/MCP_TOOLS.md`](docs/MCP_TOOLS.md) for detailed schemas and usage.

## 📁 Project Structure

```text
twiggy-genie/
│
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
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── hooks/
│   ├── lib/
│   └── types/
│
├── dataset/
│   ├── restaurants/
│   ├── dishes/
│   └── intents/
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API.md
│   ├── MCP_TOOLS.md
│   ├── SECURITY.md
│   └── EVALUATION.md
│
├── scripts/
├── docker-compose.yml
└── README.md
```

## 🔮 Future Improvements

- MCP OAuth 2.1 authentication.
- Real-time restaurant and dish availability.
- Google Maps-based distance and ETA calculation.
- Payment gateway integration.
- Multi-restaurant carts.
- Advanced restaurant personalization.
- Automated end-to-end browser testing.
- Real-time order notifications.

## 👩‍💻 Built With

Twiggy Genie explores how conversational AI and the Model Context Protocol can work together to create a safer, more intuitive food ordering experience.

The project focuses on three important ideas:

- **Natural interaction:** Customers should be able to describe what they want instead of navigating complicated filters.
- **Shared AI capabilities:** The same commerce tools should work across multiple MCP-compatible assistants.
- **Backend-enforced trust:** Important security and ordering decisions must remain under backend control.

---

\<p align="center">
&#x20; \<strong>Made with ❤️ and a love for food.\</strong>
&#x20; \<br/>
&#x20; \<strong>Twiggy Genie — Your cravings, one conversation away.\</strong>
\</p>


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