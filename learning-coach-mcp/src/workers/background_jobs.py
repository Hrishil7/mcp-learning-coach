import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import os
from src.utils.logger import logger
from src.ingestion.content_fetcher import content_fetcher
from src.ingestion.embedder import embedder
from src.utils.database import db

# In a real app, we would fetch all sources from DB.
async def scrape_job():
    logger.info("Starting scheduled scrape job")
    try:
        sources = await db.fetch("SELECT id, url, type FROM sources")
        for source in sources:
            if source['type'] == 'rss':
                await content_fetcher.fetch_and_store_from_rss(source['id'], source['url'])
            elif source['type'] == 'html':
                await content_fetcher.fetch_and_store_from_html(source['id'], source['url'])
    except Exception as e:
        logger.error(f"Scrape job failed: {e}")

async def embed_job():
    logger.info("Starting scheduled embed job")
    try:
        await embedder.embed_and_store_pending_content(batch_size=50)
    except Exception as e:
        logger.error(f"Embed job failed: {e}")

def start_scheduler():
    scheduler = AsyncIOScheduler()

    scrape_cron = os.getenv("SCRAPE_CRON", "*/30 * * * *")

    scheduler.add_job(scrape_job, CronTrigger.from_crontab(scrape_cron))
    # Run embedding frequently
    scheduler.add_job(embed_job, 'interval', minutes=5)

    scheduler.start()
    logger.info("Scheduler started")
    return scheduler
