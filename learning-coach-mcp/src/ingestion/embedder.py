import os
import asyncio
from typing import List, Tuple
from src.utils.database import db
from src.utils.openai_client import openai_client
from src.utils.hf_client import hf_client
from src.utils.logger import logger

class Embedder:
    def __init__(self):
        self.chunk_size = int(os.getenv("CHUNK_SIZE", "1000"))
        # Using ~4 chars per token estimation if not using tiktoken
        self.chunk_chars = self.chunk_size * 4

    def _chunk_text(self, text: str) -> List[str]:
        """Simple character-based chunking."""
        chunks = []
        for i in range(0, len(text), self.chunk_chars):
            chunks.append(text[i:i + self.chunk_chars])
        return chunks

    async def embed_and_store_pending_content(self, batch_size: int = 10):
        """Finds content without embeddings and processes them."""
        # Find content where id is not in embeddings table (simplification)
        # Better: WHERE id NOT IN (SELECT content_id FROM embeddings)

        rows = await db.fetch("""
            SELECT id, raw_text FROM content
            WHERE id NOT IN (SELECT content_id FROM embeddings)
            LIMIT $1
        """, batch_size)

        if not rows:
            logger.info("No pending content to embed.")
            return

        logger.info(f"Processing {len(rows)} items for embedding.")

        for row in rows:
            content_id = row['id']
            text = row['raw_text']

            chunks = self._chunk_text(text)

            for chunk in chunks:
                try:
                    # Primary: OpenAI
                    try:
                        vector = await openai_client.get_embedding(chunk)
                        model = openai_client.embedding_model
                    except Exception as e:
                        logger.warning(f"OpenAI embedding failed, trying fallback: {e}")
                        vector = await hf_client.get_embedding(chunk)
                        model = "hf-fallback"

                    await db.execute("""
                        INSERT INTO embeddings (content_id, model, vector, dimension)
                        VALUES ($1, $2, $3, $4)
                    """, content_id, model, str(vector), len(vector))

                except Exception as e:
                    logger.error(f"Failed to embed content {content_id}: {e}")

embedder = Embedder()
