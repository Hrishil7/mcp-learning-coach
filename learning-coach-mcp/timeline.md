# Timeline

## Day 1: Setup & Schema
- Initialize repo, Docker, Postgres with pgvector.
- Define DB schema (Users, Sources, Content, Embeddings, Digests).
- Create migrations and basic DB utility.

## Day 2: Server & Tools
- Setup FastMCP server.
- Implement basic tools definitions (`add_content_source`, `generate_daily_digest`).
- Implement Admin API skeleton.

## Day 3: Ingestion & Embedding
- Implement `ContentFetcher` (RSS/HTML).
- Implement `Embedder` with OpenAI and HF fallback.
- Add background scheduler for scraping.

## Day 4: RAG & Intelligence
- Implement `DigestGenerator`.
- Implement RAGAS scoring (Vector + Recency + Topic).
- Integrate LLM for digest generation.
- Add search tool.

## Day 5: Polish & Ship
- Add Authentication (API Key).
- Add Metrics.
- Write Tests and Examples.
- Documentation (README, Demo).
- CI/CD Setup.
