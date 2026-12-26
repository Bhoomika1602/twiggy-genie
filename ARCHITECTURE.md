# TWIGGY GENIE — System Architecture

## 1. Overview

TWIGGY GENIE is a conversational AI-powered food ordering system built around three major components:

1. **Twiggy Commerce API** — manages users, restaurant discovery, menus, carts and orders.
2. **Genie Agent** — interprets natural-language requests, maintains conversational context and decides which operations are required.
3. **Remote MCP Server** — exposes commerce capabilities as structured tools that the AI agent can discover and invoke.

The system uses PostgreSQL for persistent storage and a React-based web interface for user interaction.

The core architectural principle is:

> The AI agent interprets user intent; the commerce backend validates and executes transactions.

This separation keeps business rules and transactional operations under backend control.

---

## 2. High-Level System Architecture

```mermaid
flowchart TD
    U["User"] --> UI["React + TypeScript Frontend"]
    UI --> AG["Genie AI Agent"]

    AG --> LLM["LLM Provider"]
    LLM --> AG

    AG --> MCP["Remote MCP Server<br/>Streamable HTTP"]
    MCP --> API["Twiggy Commerce API"]
    API --> DB[("PostgreSQL Database")]

    DB --> API
    API --> MCP
    MCP --> AG
    AG --> UI
    UI --> U
```

### Component responsibilities

| Component | Responsibility |
|---|---|
| Frontend | Chat interface, user interaction, profile context and cart experience |
| Genie Agent | Intent interpretation, conversation handling and tool selection |
| LLM Provider | Natural-language understanding and response generation |
| MCP Server | Structured tool discovery and execution |
| Commerce API | Authentication, validation and commerce business logic |
| PostgreSQL | Persistent application data |

---

## 3. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend API | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| AI integration | Groq and Gemini fallback |
| Agent model | Qwen through Groq (configured provider) |
| Tool integration | Model Context Protocol |
| MCP transport | Streamable HTTP |
| Automated testing | Pytest |
| Evaluation | Custom Python evaluation script |

---

## 4. Core Request Lifecycle

A typical food-ordering request follows this sequence:

1. The user submits a natural-language request through the web application.
2. The frontend forwards the request and relevant user context to the Genie Agent.
3. The agent interprets the request and determines the information or action required.
4. The agent discovers and invokes the relevant MCP tool.
5. The MCP server communicates with the Commerce API.
6. The Commerce API validates the request and applies business rules.
7. PostgreSQL stores or retrieves the required application data.
8. The result travels back through the MCP server to the agent.
9. The agent generates a user-facing response.

The agent uses structured tool results rather than treating generated text as proof that a transaction succeeded.

---

## 5. MCP Integration

The MCP server exposes commerce operations through structured tools.

### Tool catalogue

| Tool | Description |
|---|---|
| `search_restaurants` | Finds restaurants using supported search criteria |
| `get_menu` | Retrieves a restaurant's menu |
| `add_to_cart` | Adds a selected dish to the user's cart |
| `view_cart` | Retrieves the current cart |
| `update_cart_item` | Changes a cart item's quantity |
| `remove_cart_item` | Removes an item from the cart |
| `preview_order` | Generates an order preview and confirmation details |
| `place_order` | Places an order after required confirmation |
| `track_order` | Retrieves order status |
| `cancel_order` | Cancels an eligible order |

### Why MCP?

MCP provides a standardized interface between the AI agent and application capabilities.

This design offers:

- Separation between AI reasoning and business execution.
- Structured tool inputs and outputs.
- Easier integration of additional tools.
- Centralized enforcement of commerce rules.
- A reusable interface for MCP-compatible clients.

The MCP server uses Streamable HTTP transport.

---

## 6. Agent Decision and Order Confirmation Flow

The Genie Agent follows a tool-driven workflow rather than attempting to complete an order using generated text alone.

```mermaid
flowchart TD
    A["User food request"] --> B["Interpret intent and constraints"]
    B --> C["Search restaurants"]
    C --> D["Retrieve relevant menus"]
    D --> E["Match dishes to constraints"]
    E --> F["Add selected items to cart"]
    F --> G["Preview order"]
    G --> H["Show items, total and ETA"]
    H --> I{"User explicitly confirms?"}
    I -->|No| J["Wait, clarify or modify cart"]
    I -->|Yes| K["Validate confirmation"]
    K --> L["Place order"]
    L --> M["Return backend order result"]
    M --> N["Track or cancel order"]
```

### Confirmation principle

Order placement is a consequential operation. Therefore, the agent must obtain explicit user approval after presenting an order preview.

The preview provides the user with an opportunity to inspect the order before it is placed.

The backend remains responsible for validating the confirmation and executing the transaction.

---

## 7. Commerce Business Rules and Guardrails

The Commerce API acts as the enforcement layer for transactional rules.

Important validation areas include:

- **Authentication:** Requests must be associated with an authenticated user.
- **User isolation:** Cart and order operations must use the relevant user's context.
- **Dietary preferences:** Dish selection must respect the user's dietary profile.
- **Allergen restrictions:** Allergen constraints must be checked against dish information.
- **Restaurant availability:** Closed restaurants must not be treated as available for ordering.
- **Budget constraints:** Search and order operations must respect applicable budget rules.
- **Delivery estimates:** ETA calculations are handled by backend logic.
- **Order confirmation:** Order placement requires a valid preview confirmation.
- **High-value orders:** Additional confirmation is required for orders above the configured threshold.

These controls are intended to prevent the AI agent from bypassing application-level validation.

---

## 8. Data Architecture

PostgreSQL provides persistent storage for the commerce application.

The main conceptual data domains are:

| Data domain | Purpose |
|---|---|
| Users and profiles | Authentication and user preferences |
| Restaurants | Restaurant details, city, cuisine and availability |
| Dishes | Menu information, pricing and dietary/allergen attributes |
| Carts | User-specific cart contents |
| Orders | Order records and lifecycle information |
| Order items | Dishes and quantities associated with orders |
| Confirmation data | Validation of order-preview approval |

### Relationship overview

```mermaid
erDiagram
    USER ||--|| PROFILE : has
    USER ||--o{ CART : owns
    CART ||--o{ CART_ITEM : contains
    RESTAURANT ||--o{ DISH : offers
    DISH ||--o{ CART_ITEM : selected_in
    USER ||--o{ ORDER : places
    ORDER ||--o{ ORDER_ITEM : contains
    DISH ||--o{ ORDER_ITEM : references
    RESTAURANT ||--o{ ORDER : receives
```

This diagram represents the conceptual relationships between the main commerce entities. Exact database constraints and table definitions are maintained in the backend models and migrations.

---

## 9. Authentication and Request Isolation

The application uses token-based authentication.

The evaluation token endpoint provides a way to create an authenticated evaluation user with a supplied profile.

The authenticated context is used when accessing user-specific commerce operations.

Important security considerations:

- Do not expose API credentials in frontend source code.
- Keep database credentials and JWT secrets in environment variables.
- Do not commit `.env` files.
- Validate user ownership before accessing carts and orders.
- Do not trust user-generated or model-generated values for transactional authorization.
- Validate confirmation identifiers on the backend.

---

## 10. Evaluation and Quality Assurance

The project includes automated backend tests and a custom evaluation script for natural-language ordering intents.

The evaluation dataset contains 40 sample intents.

The evaluation framework is designed to assess:

- Task completion.
- Constraint satisfaction.
- Constraint violations.
- MCP tool usage.
- Average tool calls.
- Response latency.
- Provider failures and unverified outcomes.
- Token usage and cost, where available.

Evaluation results should be reported using completed, verified runs. Provider rate limits and incomplete runs must be distinguished from successful task execution.

---

## 11. Engineering Decisions and Trade-offs

### Separate agent reasoning from commerce execution

The agent handles language understanding and tool selection, while the backend handles business rules and persistent transactions.

**Trade-off:** This adds an MCP communication layer, but improves separation of concerns and makes commerce operations reusable.

### Use structured MCP tools

The agent invokes typed application operations rather than generating arbitrary database operations.

**Trade-off:** Tool calls introduce additional latency, but provide a more controlled execution interface.

### Keep transactional validation in the backend

Important checks are performed by the commerce layer rather than depending exclusively on the LLM.

**Trade-off:** Some validation logic exists outside the agent, but this is necessary for reliable transactional behavior.

### Use an LLM provider fallback

The agent is configured to use multiple providers.

**Trade-off:** Provider fallback can improve availability, but different providers may have different rate limits, response behavior and tool-calling reliability.

---

## 12. Future Improvements

Potential improvements include:

- More robust multi-turn conversation state management.
- Improved agent reliability under provider rate limits.
- Better observability for MCP calls and LLM usage.
- More comprehensive evaluation coverage.
- Richer real-time order tracking in the chat interface.
- Persistent preference memory and improved personalization.

---

## 13. Project Context

**Project:** TWIGGY GENIE  
**Competition:** AccioJob India AI Open — Round 2  
**Track:** AI Engineer Build

The architecture is designed to demonstrate how conversational AI can interact with structured commerce systems through standardized tools while keeping transactional execution and validation under backend control.
