# Developer Notes

## Scaling Improvements
1. **Vector DB**: For >10M vectors, migrate from pgvector to dedicated vector DBs like Pinecone, Milvus, or Qdrant for better performance and filtering options.
2. **Ingestion**: Move ingestion to a distributed task queue (Celery/Redis) instead of in-process asyncio jobs.
3. **Caching**: Redis for caching embeddings and LLM responses.
4. **Chunking**: Implement smarter semantic chunking rather than fixed characters.

## Observability
- **Sentry**: Add Sentry for error tracking.
- **Log Aggregation**: Ship JSON logs to ELK or Datadog.
- **Tracing**: Add OpenTelemetry to trace MCP tool calls -> DB -> LLM.

## Alternatives Considered
- **LangChain**: Not used to keep the core lightweight and explicit.
- **SQLAlchemy ORM**: Used raw asyncpg for performance and explicit SQL control, but Alembic used for migrations.
