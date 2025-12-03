# Demo Instructions

## Prerequisites
- Docker & Docker Compose
- API Key configured in `.env` (or use default `secret-key` for test)

## Step 1: Start Server
```bash
cp .env.example .env
# Edit .env: Set API_KEY="my-secret-key"
docker-compose up --build
```
Wait for `Server starting up...`

## Step 2: Migrate DB
Open new terminal:
```bash
./scripts/migrate.sh
```

## Step 3: Seed Data (Offline Mode)
To demo without paying OpenAI:
```bash
docker-compose exec app python scripts/seed_example_data.py --offline-demo
```
This adds a user, a source, and dummy content/embeddings.

## Step 4: Configure Claude Desktop
Add to `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "learning-coach": {
      "command": "docker",
      "args": ["exec", "-i", "learning-coach-mcp-app-1", "uvicorn", "src.server:mcp", "--host", "0.0.0.0", "--port", "8080"],
      "env": {
        "X-API-KEY": "my-secret-key"
      }
    }
  }
}
```
Restart Claude Desktop.

## Step 5: Demo Flow (Claude)

1. **Ask Claude**: "I want to start learning Python. Can you check if I have any progress recorded?"
   - Tool Call: `update_progress` or `generate_daily_digest` (checking user).

2. **Add Source**: "Please add https://www.reddit.com/r/Python/.rss as a source."
   - Tool Call: `add_content_source`

3. **Get Digest**: "Generate my daily digest for Python."
   - Tool Call: `generate_daily_digest`
   - Result: JSON with insights.

4. **Search**: "Find insights about 'Variables'."
   - Tool Call: `search_insights`

## Step 6: Admin Actions (Curl)

Trigger Scrape:
```bash
curl -X POST http://localhost:8080/admin/scrape \
  -H "X-API-KEY: my-secret-key"
```

Check Metrics:
```bash
curl http://localhost:8080/metrics
```
