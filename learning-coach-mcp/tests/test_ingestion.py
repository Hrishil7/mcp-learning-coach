import pytest
from src.ingestion.content_fetcher import ContentFetcher
from unittest.mock import MagicMock, patch

@pytest.mark.asyncio
async def test_fingerprint():
    cf = ContentFetcher()
    f1 = cf._compute_fingerprint("Hello World")
    f2 = cf._compute_fingerprint("Hello World")
    f3 = cf._compute_fingerprint("Hello Python")
    assert f1 == f2
    assert f1 != f3

@pytest.mark.asyncio
async def test_chunking():
    from src.ingestion.embedder import Embedder
    emb = Embedder()
    emb.chunk_chars = 10
    chunks = emb._chunk_text("123456789012345")
    assert len(chunks) == 2
    assert chunks[0] == "1234567890"
    assert chunks[1] == "12345"
