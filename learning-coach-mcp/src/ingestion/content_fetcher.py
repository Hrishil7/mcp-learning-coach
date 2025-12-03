import hashlib
import feedparser
import httpx
import asyncio
from bs4 import BeautifulSoup
from src.utils.database import db
from src.utils.logger import logger
from datetime import datetime
from typing import Optional, List
import uuid

class ContentFetcher:
    def _compute_fingerprint(self, text: str) -> str:
        """Compute SHA256 fingerprint of the cleaned text."""
        return hashlib.sha256(text.encode('utf-8')).hexdigest()

    async def fetch_and_store_from_rss(self, source_id: uuid.UUID, url: str):
        logger.info(f"Fetching RSS feed: {url}")
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url)
                response.raise_for_status()
                content = response.text
        except Exception as e:
            logger.error(f"Failed to fetch RSS {url}: {e}")
            return

        feed = feedparser.parse(content)

        for entry in feed.entries:
            title = entry.get("title", "No Title")
            link = entry.get("link", "")
            summary = entry.get("summary", "")
            # Try to get content, fall back to summary
            if 'content' in entry:
                raw_text = entry.content[0].value
            else:
                raw_text = summary

            # Simple cleaning: remove HTML tags for fingerprinting
            soup = BeautifulSoup(raw_text, "html.parser")
            cleaned_text = soup.get_text(separator=" ", strip=True)

            if not cleaned_text:
                continue

            fingerprint = self._compute_fingerprint(cleaned_text)

            # published_at
            published_parsed = entry.get("published_parsed") or entry.get("updated_parsed")
            if published_parsed:
                published_at = datetime(*published_parsed[:6])
            else:
                published_at = datetime.now()

            # Deduplication check via DB constraint or check
            # We use upsert (ON CONFLICT DO NOTHING) logic
            try:
                # Store
                await db.execute("""
                    INSERT INTO content (source_id, title, url, author, published_at, raw_text, summary, topics, fingerprint, ingested_at)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, NOW())
                    ON CONFLICT (fingerprint) DO UPDATE
                    SET ingested_at = NOW() -- Just touch it to show it's alive
                """, source_id, title, link, entry.get("author"), published_at, cleaned_text, summary, [], fingerprint)
                logger.debug(f"Stored RSS item: {title}")
            except Exception as e:
                logger.error(f"Error storing RSS item {title}: {e}")

        # Update source metadata
        await db.execute("UPDATE sources SET metadata = jsonb_set(COALESCE(metadata, '{}'::jsonb), '{last_checked}', $1::jsonb) WHERE id = $2",
                         f'"{datetime.now().isoformat()}"', source_id)


    async def fetch_and_store_from_html(self, source_id: uuid.UUID, url: str):
        logger.info(f"Fetching HTML: {url}")
        try:
            async with httpx.AsyncClient(follow_redirects=True) as client:
                response = await client.get(url)
                response.raise_for_status()
                html = response.text
        except Exception as e:
            logger.error(f"Failed to fetch HTML {url}: {e}")
            return

        soup = BeautifulSoup(html, "html.parser")

        # Heuristics for main content
        # Remove nav, footer, script, style
        for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
            tag.decompose()

        title = soup.title.string if soup.title else "No Title"

        # Try to find main article
        article = soup.find('article')
        if article:
            text_content = article.get_text(separator=" ", strip=True)
        else:
            text_content = soup.get_text(separator=" ", strip=True)

        if not text_content:
            return

        fingerprint = self._compute_fingerprint(text_content)

        try:
            await db.execute("""
                INSERT INTO content (source_id, title, url, author, published_at, raw_text, summary, topics, fingerprint, ingested_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, NOW())
                ON CONFLICT (fingerprint) DO UPDATE
                SET ingested_at = NOW()
            """, source_id, title, url, None, datetime.now(), text_content, text_content[:500], [], fingerprint)
            logger.info(f"Stored HTML content: {title}")
        except Exception as e:
            logger.error(f"Error storing HTML content {title}: {e}")

        await db.execute("UPDATE sources SET metadata = jsonb_set(COALESCE(metadata, '{}'::jsonb), '{last_checked}', $1::jsonb) WHERE id = $2",
                         f'"{datetime.now().isoformat()}"', source_id)

content_fetcher = ContentFetcher()
