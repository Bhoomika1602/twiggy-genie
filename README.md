# Twiggy Genie

AI food ordering over MCP. Status: Day 1, Step 1 (foundation only).

## Setup (from the repo root)
    cp .env.example .env                  # set POSTGRES_PASSWORD
    docker compose up -d db
    cd backend
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env                  # same password, plus JWT_SECRET
    pytest
    uvicorn app.main:app --reload

Check: http://localhost:8000/health and /health/db

## Dataset
Put the supplied files, unchanged, in backend/app/seed/data/.

## Checklist
- [ ] Setup verified locally
- [ ] Models and migrations
- [ ] Auth, profiles, /api/eval/token
- [ ] Seed data, search and menu APIs
- [ ] Cart, orders, safety
- [ ] MCP server (8 tools)
- [ ] Agent and frontend
- [ ] Evals, docs, deployment

## AI usage log
- 22 Dec 2026: Claude generated the initial scaffold (config, database, health checks).
