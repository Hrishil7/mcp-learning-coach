# Learning Coach MCP

A production-ready backend for a "Build Your Own AI Learning Coach" using Model Context Protocol (MCP).

## Features

- **Ingestion**: Fetches content from RSS and HTML sources, dedupes using SHA256 fingerprints.
- **RAG Pipeline**: Uses `pgvector` for semantic search and RAGAS scoring (Similarity + Recency + Topic Match).
- **Digests**: Generates personalized daily learning digests via OpenAI (GPT-4o).
- **MCP Server**: Exposes tools for Claude Desktop (`generate_daily_digest`, `add_content_source`, etc.).
- **Admin API**: REST endpoints for manual triggering of scrape/embed jobs.
- **Monitoring**: Prometheus metrics at `/metrics`.

## Quick Start

### 1. Setup Environment
Copy `.env.example` to `.env` and fill in your keys.
```bash
cp .env.example .env
```
Generate a secure `API_KEY` for protecting admin/tool usage.

### 2. Run with Docker
```bash
docker-compose up --build
```
This starts:
- Postgres (with pgvector) on port 5432
- MCP Server on port 8080

### 3. Migrations
In a new terminal:
```bash
./scripts/migrate.sh
```
Or manually:
```bash
docker-compose exec app alembic upgrade head
```

### 4. Seed Data (Optional)
To see it in action without waiting for ingestion:
```bash
# Seed with synthetic embeddings (Offline Mode)
docker-compose exec app python scripts/seed_example_data.py --offline-demo

# OR Seed with real OpenAI embeddings
docker-compose exec app python scripts/seed_example_data.py
```

## Claude Desktop Configuration

To use the tools in Claude Desktop, add the following to your config (e.g., `~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "learning-coach": {
      "command": "docker",
      "args": ["exec", "-i", "learning-coach-mcp-app-1", "uvicorn", "src.server:mcp", "--host", "0.0.0.0", "--port", "8080"],
      "env": {
        "X-API-KEY": "YOUR_SECURE_KEY"
      }
    }
  }
}
```
*Note: Since the server runs over HTTP (SSE/Stdio), the exact integration depends on if you use `sse` or `stdio` transport. FastMCP supports both. For `stdio` over docker, use the command above. For HTTP/SSE, point to the URL.*

**Important**: Currently, Claude Desktop handles auth headers for HTTP MCP servers differently. Ensure you configure headers if using an HTTP bridge. The admin API requires `X-API-KEY`.

## API Documentation

### Admin Endpoints
Protected by `X-API-KEY` header.

- `POST /admin/scrape?source_id=...`: Trigger ingestion.
- `POST /admin/embed`: Trigger embedding generation.
- `GET /metrics`: Prometheus metrics.
- `GET /health`: Health check.

### MCP Tools
See `tools_schema.json` for full definitions.

1. `generate_daily_digest(user_id)`
2. `add_content_source(user_id, url, type)`
3. `update_progress(user_id, current_week, current_topics)`
4. `search_insights(user_id, query, top_k)`

## Development

- **Run Local**: `./scripts/run_local.sh`
- **Tests**: `pytest tests/`

## Offline Demo Mode
Set `OFFLINE_MODE=true` in `.env` or use `--offline-demo` in seed script. This bypasses OpenAI/HF and returns mock data/embeddings.
