import json
import os
from openai import AsyncOpenAI
from typing import List, Optional
from src.utils.retry_policy import async_retry, run_with_semaphore
from src.utils.logger import logger

class OpenAIClient:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.client = AsyncOpenAI(api_key=self.api_key) if self.api_key else None
        self.embedding_model = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
        self.gpt_model = os.getenv("GPT_MODEL", "gpt-4o")
        self.expected_dim = int(os.getenv("EMBEDDING_DIM", "1536"))
        self.offline_mode = os.getenv("OFFLINE_MODE", "false").lower() == "true"

    @async_retry
    async def get_embedding(self, text: str) -> List[float]:
        if self.offline_mode:
            logger.info("Generating synthetic embedding (Offline Mode)")
            import random
            return [random.random() for _ in range(self.expected_dim)]

        if not self.client:
            raise ValueError("OPENAI_API_KEY not set")

        text = text.replace("\n", " ")

        async def _call():
            response = await self.client.embeddings.create(
                input=[text],
                model=self.embedding_model
            )
            return response.data[0].embedding

        embedding = await run_with_semaphore(_call())

        if len(embedding) != self.expected_dim:
            raise ValueError(f"Embedding dimension mismatch: expected {self.expected_dim}, got {len(embedding)}")

        return embedding

    @async_retry
    async def generate_completion(self, messages: List[dict], response_format=None) -> str:
        if self.offline_mode:
            logger.info("Generating synthetic completion (Offline Mode)")
            return json.dumps([{"title": "Offline Insight", "level": "Beginner", "short_explanation": "Offline mode active.", "actionable_exercise": "Check config.", "sources": [], "relevance_score": 1.0}])

        if not self.client:
            raise ValueError("OPENAI_API_KEY not set")

        async def _call():
            kwargs = {
                "model": self.gpt_model,
                "messages": messages,
                "temperature": 0.7,
            }
            if response_format:
                kwargs["response_format"] = response_format

            response = await self.client.chat.completions.create(**kwargs)
            return response.choices[0].message.content

        return await run_with_semaphore(_call())

openai_client = OpenAIClient()
