# TWIGGY GENIE 🍔
### An AI-Powered Food Ordering Agent Built with MCP

**TWIGGY GENIE** is an AI-powered food-ordering application that allows users to discover restaurants, explore menus, manage carts, and place and track orders through natural-language conversations.

Built for the **AccioJob India AI Open – Round 2 (AI Engineer Build)**, the project combines a conversational AI agent, a commerce backend, and a remote Model Context Protocol (MCP) server to demonstrate how AI agents can interact with real-world transactional systems.

> **Project status:** Core application implemented; final evaluation, deployment, and submission verification in progress.

---

## ✨ Key Features

### 1. Conversational Food Ordering
- Understands natural-language food requests.
- Finds restaurants and dishes based on user requirements.
- Supports multi-turn conversations.
- Uses restaurant and menu information to guide recommendations.
- Supports a preview-and-confirm ordering workflow.

### 2. Personalized Food Discovery
- User dietary preferences.
- Allergen restrictions.
- City-based restaurant discovery.
- Budget-aware food selection.
- Restaurant availability and delivery-time constraints.

### 3. Complete Commerce Workflow
- Restaurant search and menu exploration.
- Add, update, view, and remove cart items.
- Order preview before placement.
- Order placement and confirmation.
- Order tracking and cancellation.

### 4. AI Agent with MCP Integration
The Genie agent interacts with the commerce backend through a remote Streamable HTTP MCP server.

The MCP integration separates the agent's reasoning from the execution of commerce operations, allowing the AI to use structured tools rather than directly modifying application data.

### 5. Safety and Order Guardrails
- Dietary and allergen validation.
- Restaurant availability checks.
- Budget and delivery-time constraints.
- Explicit confirmation before order placement.
- Additional confirmation for high-value orders.
- Backend-side validation of transactional operations.

---

## 🏗️ Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| AI integration | Groq, Gemini fallback |
| AI model | Qwen via Groq (configured in the agent) |
| Agent communication | Model Context Protocol (MCP) |
| MCP transport | Streamable HTTP |
| Data validation | Pydantic |
| Testing | Pytest |
| Dataset | Supplied Twiggy Genie restaurant and dish dataset |

---

## 🧠 How It Works

1. **User:** Enters a food request in the Genie chat interface.
2. **Frontend:** Sends the conversation and user context to the agent.
3. **Genie Agent:** Interprets the request and determines which commerce operations are needed.
4. **MCP Server:** Exposes structured tools for restaurant discovery, menu retrieval, cart management, and order operations.
5. **Commerce API:** Validates requests, applies business rules, and interacts with PostgreSQL.
6. **Agent:** Uses the returned results to respond to the user and guide the ordering workflow.

The agent follows a preview-and-confirm approach before placing an order.

---

## 🛠️ MCP Tools

The MCP server exposes the following commerce tools:

| Tool | Purpose |
|---|---|
| `search_restaurants` | Search restaurants using supported filters |
| `get_menu` | Retrieve a restaurant's menu |
| `add_to_cart` | Add dishes to the cart |
| `view_cart` | Retrieve current cart contents |
| `update_cart_item` | Update cart item quantities |
| `remove_cart_item` | Remove items from the cart |
| `preview_order` | Calculate and preview an order |
| `place_order` | Place an order after confirmation |
| `track_order` | Retrieve order status |
| `cancel_order` | Cancel an eligible order |

---

## 🔐 Business Rules and Validation

The commerce backend is responsible for enforcing transactional rules rather than relying only on the AI agent.

The application includes validation for:

- User authentication and profile context.
- Per-user cart and order data.
- Dietary and allergen restrictions.
- Restaurant operating status.
- Budget and order constraints.
- Delivery fee and ETA calculations.
- Preview confirmation and confirmation expiry.
- Additional confirmation for high-value orders.

---

## 📊 Dataset

The project uses the supplied Twiggy Genie dataset:

- **120 restaurants**
- **3,000 dishes**
- **40 sample evaluation intents**

The dataset is used for restaurant discovery, menu retrieval, filtering, and agent evaluation.

Dataset location:

`dataset/twiggy_genie_v1/`

---

## 🚀 Getting Started

### Prerequisites

- Python 3.12+
- Node.js and npm
- PostgreSQL 17 (or a compatible PostgreSQL version)
- Git
- API credentials for the configured AI providers

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd twiggy-genie
```

### 2. Configure environment variables

Create the required environment files using the provided examples.

```bash
# Windows PowerShell
Copy-Item .env.example .env
```

Configure the required database credentials, JWT secret, and AI provider API keys in the appropriate environment file.

**Never commit `.env` files or API secrets.**

### 3. Set up the Python environment

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r .\backend\requirements.txt
```

### 4. Start the Commerce API

```powershell
cd backend

$env:PYTHONPATH=(Resolve-Path ..).Path

python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

API health check:

`http://127.0.0.1:8000/health`

API documentation:

`http://127.0.0.1:8000/docs`

### 5. Start the MCP Server

Open another terminal:

```powershell
cd <PROJECT_ROOT>

.\.venv\Scripts\Activate.ps1

python -m mcp_server.server
```

MCP endpoint:

`http://127.0.0.1:8001/mcp`

### 6. Start the Frontend

Open another terminal:

```powershell
cd frontend

npm install
npm run dev
```

Open the local frontend URL printed by Vite.

### 7. Run Tests

From the project root, activate the Python environment and run:

```powershell
pytest -v
```

---

## 📈 Evaluation

The project includes an evaluation script that runs natural-language ordering intents against the real agent.

Run it from the project root with the backend, MCP server, database, and configured AI provider available:

```powershell
python .\scripts\evaluate_intents.py --count 40
```

The evaluation is intended to measure:

- Task success rate.
- Constraint violations.
- Tool-call count.
- Response latency.
- Provider errors and unverified outcomes.
- Token usage and cost, where available.

**Evaluation results:** Final verified results will be added here after a successful end-to-end run. Provider rate limits and incomplete runs will be reported transparently rather than counted as successful evaluations.

---

## 🧪 Testing and Quality

The project uses automated tests to validate backend functionality and business rules.

Key testing areas include:

- API and database operations.
- Authentication and user isolation.
- Restaurant and menu filtering.
- Cart operations.
- Order preview and placement.
- Order lifecycle operations.
- Agent tool interactions.
- Evaluation intent execution.

---

## 📁 Project Structure

```text
twiggy-genie/
│
├── agent/                 # Agent-related components
├── backend/               # FastAPI commerce backend
├── dataset/               # Restaurant and dish dataset
├── docs/                  # Project documentation
├── evals/                 # Evaluation resources
├── frontend/              # React + TypeScript application
├── mcp_server/             # MCP server and tool definitions
├── scripts/                # Evaluation and utility scripts
│
├── README.md
├── ARCHITECTURE.md
└── .env.example
```

---

## 🖥️ Demo

- **Live Application:** [Add deployed application URL]
- **GitHub Repository:** [Add public repository URL]
- **Demo Video:** [Add link, if available]

Screenshots and a demonstration of the complete ordering workflow will be added here.

---

## 🧠 AI Usage and Development Notes

AI tools were used as development assistants for selected tasks, including:

- Initial project scaffolding and setup.
- Code assistance and debugging.
- Agent workflow development.
- Test and evaluation development.
- Documentation preparation.

The project integrates AI into the actual application through the Genie conversational agent. Commerce operations and transactional validations are handled by the backend and MCP tools.

---

## 🔮 Future Improvements

- More robust multi-turn conversation handling.
- Improved agent evaluation and reliability.
- Richer real-time order updates.
- Better preference memory across conversations.
- More comprehensive observability and cost tracking.

---

## 👩‍💻 Built For

**AccioJob India AI Open – Round 2 | AI Engineer Build**

**TWIGGY GENIE** — Bringing conversational AI and real-world commerce operations together.
