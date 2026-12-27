# 🏗️ Twiggy Genie — System Architecture

## 1. Overview

Twiggy Genie is a conversational food discovery and ordering platform built around a shared commerce backend.

Customers interact through a Next.js application. A conversational AI agent interprets their requests and uses backend capabilities to discover restaurants, retrieve menus, manage carts, and guide the ordering process.

The same commerce capabilities are exposed through a Model Context Protocol (MCP) server for compatible external AI clients.

The main architectural principle is:

> The AI interprets and assists. The backend validates and controls.

The backend is the authority for authentication, business rules, cart validation, and order placement.

## 2. High-Level Architecture

```mermaid
flowchart TD
    Customer["Customer"]
    Web["Next.js Web Application"]
    External["External MCP Clients<br/>Claude Desktop / Cursor / MCP Inspector"]

    API["FastAPI Backend"]
    Auth["Authentication and User Context"]
    Agent["Conversational AI Agent"]
    MCP["MCP Server<br/>Streamable HTTP"]
    Commerce["Shared Commerce Services"]

    Restaurant["Restaurant and Dish Discovery"]
    Cart["Cart Management"]
    Order["Order Validation and Lifecycle"]
    Security["Security and Business Rules"]

    DB[("PostgreSQL / Supabase")]

    Customer --> Web
    Web -->|"REST API / SSE"| API

    External -->|"MCP requests"| MCP
    MCP --> Commerce

    API --> Auth
    API --> Agent
    Agent --> Commerce

    Commerce --> Restaurant
    Commerce --> Cart
    Commerce --> Order
    Commerce --> Security

    Restaurant --> DB
    Cart --> DB
    Order --> DB
    Auth --> DB
    Security --> DB
```

### Component responsibilities

| Component | Responsibility |
|---|---|
| Next.js frontend | Chat interface, restaurant recommendations, cart, and order experience |
| FastAPI backend | API endpoints, request handling, authentication, and orchestration |
| AI agent | Understands natural-language requests and selects relevant backend capabilities |
| Commerce services | Implements restaurant discovery, menus, cart operations, and order workflows |
| MCP server | Exposes commerce operations to compatible external MCP clients |
| PostgreSQL | Stores application and commerce data |
| Security layer | Enforces identity, authorization, validation, and confirmation requirements |

## 3. Main Application Flow

### 3.1 Conversational discovery

```mermaid
sequenceDiagram
    participant U as Customer
    participant F as Next.js Frontend
    participant A as FastAPI
    participant AI as AI Agent
    participant C as Commerce Services
    participant DB as PostgreSQL

    U->>F: Ask for food recommendations
    F->>A: Send authenticated chat request
    A->>AI: Provide request and conversation context
    AI->>C: Request restaurant or dish discovery
    C->>DB: Search catalog
    DB-->>C: Matching restaurants and dishes
    C-->>AI: Structured search results
    AI-->>A: Recommendation response
    A-->>F: Stream response using SSE
    F-->>U: Display answer and recommendations
```

The AI interprets customer intent, while the catalog and commerce services provide the underlying restaurant and dish information.

### 3.2 Order lifecycle

```mermaid
flowchart TD
    A["Customer selects dishes"]
    B["Add items to cart"]
    C["Review cart"]
    D["Request order preview"]
    E["Backend validates cart and order"]
    F{"Valid order?"}
    G["Return validation errors"]
    H["Create confirmation information"]
    I["Customer explicitly confirms"]
    J["Backend revalidates confirmation and cart"]
    K{"Confirmation valid?"}
    L["Reject or request a new preview"]
    M["Place order"]
    N["Return order details"]

    A --> B --> C --> D --> E --> F
    F -->|No| G
    F -->|Yes| H --> I --> J --> K
    K -->|No| L
    K -->|Yes| M --> N
```

Order placement must be authorized by backend validation and explicit customer confirmation. A natural-language statement from the AI is not, by itself, permission to place an order.

## 4. MCP Architecture

Twiggy Genie provides an MCP interface so compatible clients can access the same commerce capabilities as the web application.

```mermaid
flowchart LR
    Client1["Twiggy Genie Web App"]
    Client2["Claude Desktop"]
    Client3["Cursor"]
    Client4["MCP Inspector"]

    MCP["MCP Server<br/>Streamable HTTP"]
    Service["Shared Commerce Services"]
    Database[("PostgreSQL")]

    Client1 --> MCP
    Client2 --> MCP
    Client3 --> MCP
    Client4 --> MCP

    MCP --> Service
    Service --> Database
```

### Exposed MCP tools

| Tool | Responsibility |
|---|---|
| `search_restaurants` | Search for matching restaurants |
| `get_menu` | Retrieve a restaurant's menu |
| `add_to_cart` | Add selected dishes to a cart |
| `view_cart` | Retrieve the current cart |
| `preview_order` | Validate and preview an order |
| `place_order` | Place an explicitly confirmed order |
| `track_order` | Retrieve order progress |
| `cancel_order` | Cancel an eligible order |

The MCP layer should call shared commerce services rather than maintain a separate implementation of business rules.

This reduces the risk of different clients applying different pricing, dietary, or order-confirmation behavior.

## 5. Data Model

The following is a conceptual model of the principal application entities. Confirm exact table names, columns, and foreign-key relationships against the current database migrations before treating it as the production schema.

```mermaid
erDiagram
    USERS ||--o{ CARTS : owns
    USERS ||--o{ ORDERS : places
    RESTAURANTS ||--o{ DISHES : offers
    CARTS ||--o{ CART_ITEMS : contains
    DISHES ||--o{ CART_ITEMS : selected
    ORDERS ||--|{ ORDER_ITEMS : contains
    DISHES ||--o{ ORDER_ITEMS : referenced

    USERS {
        id identifier
        email string
        password_hash string
    }

    RESTAURANTS {
        id identifier
        name string
        city string
        cuisine string
        rating number
    }

    DISHES {
        id identifier
        restaurant_id identifier
        name string
        price number
        dietary_type string
        allergens string
        spice_level string
    }

    CARTS {
        id identifier
        user_id identifier
        version integer
    }

    CART_ITEMS {
        id identifier
        cart_id identifier
        dish_id identifier
        quantity integer
    }

    ORDERS {
        id identifier
        user_id identifier
        status string
        total_amount number
    }

    ORDER_ITEMS {
        id identifier
        order_id identifier
        dish_id identifier
        quantity integer
        unit_price number
    }
```

### Entity responsibilities

| Entity | Purpose |
|---|---|
| Users | Customer identity and authentication information |
| Restaurants | Restaurant information, location, cuisine, and ratings |
| Dishes | Menu items, prices, dietary details, and allergen information |
| Carts | Customer shopping cart and version information |
| Cart items | Selected dishes and quantities |
| Orders | Confirmed customer orders and their lifecycle |
| Order items | Items and prices associated with an order |

Additional entities may exist in the actual implementation for confirmation records, customer preferences, conversations, or order events. Add them to this diagram if they are persisted in the database.

### Data integrity considerations

- Cart operations should be associated with the authenticated customer.
- Order items should retain the price used when the order was placed.
- Order totals should be calculated and validated by backend logic.
- Cart changes should invalidate stale previews when cart-version validation is used.
- Restaurant and dish relationships should be validated before order placement.

## 6. Security Architecture

Security-sensitive operations belong in backend code, not in AI-generated responses.

| Area | Design approach |
|---|---|
| Authentication | JWT-based authentication |
| Password storage | Argon2id password hashing |
| User isolation | Use authenticated user identity for protected operations |
| Dietary rules | Validate against catalog information |
| Allergens | Handle missing allergen information cautiously |
| Budget | Validate applicable budget constraints |
| Prompt injection | Treat restaurant and dish descriptions as untrusted data |
| Order preview | Validate cart contents and order constraints |
| Confirmation | Require explicit customer approval |
| Confirmation reuse | Use single-use, expiring confirmation identifiers |
| Cart consistency | Validate cart version before placing an order |
| High-value orders | Require additional acknowledgement above ₹2,000 |

### Trust boundaries

1. **Customer input:** Treat chat messages as untrusted input.
2. **External catalog content:** Do not treat restaurant descriptions as executable instructions.
3. **AI-generated output:** Do not use AI statements as proof of payment, authorization, or order completion.
4. **Backend operations:** Authenticate users and validate business rules before sensitive operations.
5. **MCP clients:** Apply the same authentication and authorization requirements to external clients.

## 7. API and Communication Design

| Communication | Purpose |
|---|---|
| REST APIs | Authentication, profile, restaurant, cart, and order operations |
| Server-Sent Events | Stream conversational responses to the frontend |
| MCP Streamable HTTP | Expose commerce tools to compatible MCP clients |
| PostgreSQL connection | Persist application and commerce information |

The frontend communicates with FastAPI. The backend coordinates AI and commerce operations and returns structured responses to the frontend.

## 8. Important Technical Trade-offs

### 8.1 AI agent versus deterministic backend

**Decision:** Use the AI agent for language understanding and recommendations, while using backend services for critical business rules.

**Reason:** Language models can produce uncertain or inconsistent output. Pricing, authorization, and order confirmation require deterministic validation.

**Trade-off:** More backend validation and service code is required, but the system gains more predictable behavior.

### 8.2 Shared commerce services for MCP and web

**Decision:** Reuse commerce services through both the web API and MCP server.

**Reason:** Multiple clients should not implement separate versions of ordering and business rules.

**Trade-off:** The service layer needs clear interfaces and consistent authentication context, but behavior is easier to maintain across clients.

### 8.3 PostgreSQL as the primary database

**Decision:** Use a relational database for application and commerce data.

**Reason:** Customers, restaurants, dishes, carts, and orders have relationships that benefit from relational constraints and transactions.

**Trade-off:** Schema changes require migrations and careful compatibility management.

### 8.4 Server-Sent Events for chat

**Decision:** Use SSE to stream conversational responses.

**Reason:** The customer can see responses progressively without waiting for the entire response.

**Trade-off:** Streaming requires careful handling of connection failures, authentication, and incomplete responses.

### 8.5 Backend-enforced order confirmation

**Decision:** Separate order preview from final order placement.

**Reason:** A recommendation or preview should not automatically become a purchase.

**Trade-off:** The ordering flow has additional steps, but the customer has clearer control over the final action.

## 9. Deployment Architecture

The intended deployment separates the frontend, backend, and database:

```mermaid
flowchart TD
    User["Customer Browser"]
    Vercel["Frontend Hosting<br/>Next.js"]
    Backend["Backend Hosting<br/>FastAPI"]
    DB[("Supabase PostgreSQL")]
    AI["Configured AI Provider"]
    MCP["MCP Endpoint"]

    User --> Vercel
    Vercel -->|"HTTPS API / SSE"| Backend
    Backend --> DB
    Backend --> AI
    Backend --> MCP
```

The diagram represents the deployment design. Update the hosting labels and service connections to match the actual live production environment.

### Configuration and secrets

- Keep credentials in deployment environment variables.
- Never commit `.env` files or API keys.
- Use separate development and production database configurations.
- Configure CORS for the intended frontend origin.
- Keep the MCP authentication setting aligned with the server's deployed authentication behavior.

## 10. Known Limitations and Future Work

The following areas require further development or verification:

- Live restaurant availability and menu synchronization.
- Payment gateway integration.
- Distance-based restaurant discovery and ETA calculation.
- Multi-restaurant cart support.
- More advanced recommendation personalization.
- Automated browser-based end-to-end testing.
- Real-time order notifications.
- MCP OAuth 2.1 authentication.

## 11. Architecture Summary

Twiggy Genie follows a shared-backend architecture:

- Next.js provides the customer-facing experience.
- FastAPI coordinates authentication, AI requests, and commerce operations.
- The AI agent interprets natural-language requests and assists with discovery.
- Shared commerce services enforce application rules.
- MCP exposes those same capabilities to compatible external clients.
- PostgreSQL stores the application's relational data.

**The guiding principle is simple: conversational AI improves the experience, but the backend remains in control of trust and transactions.**