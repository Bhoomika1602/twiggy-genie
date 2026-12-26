# Architecture (proposed)

    React UI -> FastAPI (/api) -> Agent (Gemini) -> MCP client
                                                        |
    External MCP clients ----------------------> MCP server (/mcp)
                                                        |
    REST routes ------------------------------> Services -> PostgreSQL

- Services hold all business and safety rules. REST routes and MCP tools are thin adapters over them.
- Proposal: mcp_server/ stays a separate package, mounted at /mcp in the FastAPI app (one deployment).
- The agent reaches commerce only through MCP, using the signed-in user's token.
- Restaurant descriptions are untrusted data.

## Open decisions
- High-value orders (> Rs 2,000): needs a second, separate server-side confirmation step. How the second approval reaches the server must be designed so the LLM cannot supply it alone.
- Evaluation users give only a city: assume a documented city-centre delivery point.
