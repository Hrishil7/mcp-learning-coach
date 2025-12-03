# Submission Checklist

- [x] Repository Structure Created
- [x] Database Schema (`migrations/001_initial_schema.sql`) with `vector` extension
- [x] `docker-compose.yml` and `Dockerfile`
- [x] `.env.example` with all config keys
- [x] `requirements.txt` pinned
- [x] `src/server.py` with FastMCP and Admin API
- [x] `src/ingestion/` (Fetcher, Embedder, dedupe logic)
- [x] `src/rag/` (Digest Generator, RAGAS scoring)
- [x] `src/utils/` (DB, Logger, Retry, OpenAI/HF Clients)
- [x] `scripts/migrate.sh` and `scripts/seed_example_data.py`
- [x] `tests/` implemented
- [x] `tools_schema.json` included
- [x] `README.md` with detailed setup and demo steps
- [x] `demo_instructions.md` and `example_prompts.md`
- [x] `examples/` JSON files included
- [x] CI Workflow (`.github/workflows/ci.yml`)
- [x] API Key Auth implemented
