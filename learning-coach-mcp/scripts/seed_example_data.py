import asyncio
import os
import uuid
import json
import argparse
import random
from datetime import datetime
from src.utils.database import db
from dotenv import load_dotenv

load_dotenv()

# Dummy data
SAMPLE_CONTENT = [
    {
        "title": "Python Basics: Variables",
        "url": "https://example.com/python-vars",
        "text": "Variables in Python are containers for storing data values. Python has no command for declaring a variable. A variable is created the moment you first assign a value to it.",
        "topics": ["python", "basics"]
    },
    {
        "title": "Understanding Lists",
        "url": "https://example.com/python-lists",
        "text": "Lists are used to store multiple items in a single variable. Lists are one of 4 built-in data types in Python used to store collections of data.",
        "topics": ["python", "lists"]
    },
    {
        "title": "Introduction to Transformers",
        "url": "https://example.com/transformers",
        "text": "Transformers are a type of deep learning model that has had a profound effect on the field of natural language processing (NLP). The Attention mechanism is key. Attention(Q,K,V) = softmax(QK^T / sqrt(d_k)) V",
        "topics": ["ai", "transformers"]
    }
]

async def seed(offline: bool):
    print("Seeding data...")
    user_id = str(uuid.uuid4())

    # Create User
    await db.execute("""
        INSERT INTO users (id, email, display_name, preferences)
        VALUES ($1, 'demo@example.com', 'Demo User', '{"interests": ["python", "ai"]}')
        ON CONFLICT (email) DO NOTHING
    """, user_id)

    # Retrieve user_id if existed
    user_id = await db.fetchval("SELECT id FROM users WHERE email = 'demo@example.com'")
    print(f"User ID: {user_id}")

    # Create Source
    source_id = str(uuid.uuid4())
    await db.execute("""
        INSERT INTO sources (id, user_id, url, type, metadata)
        VALUES ($1, $2, 'https://example.com/feed', 'rss', '{}')
    """, source_id, user_id)

    # Create Content & Embeddings
    embedding_dim = int(os.getenv("EMBEDDING_DIM", "1536"))

    for item in SAMPLE_CONTENT:
        content_id = str(uuid.uuid4())
        await db.execute("""
            INSERT INTO content (id, source_id, title, url, raw_text, summary, topics, published_at, fingerprint, ingested_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, NOW(), $8, NOW())
            ON CONFLICT (fingerprint) DO NOTHING
        """, content_id, source_id, item['title'], item['url'], item['text'], item['text'][:100], item['topics'], str(uuid.uuid4()))

        # If conflict, we skip embedding creation for simplicity or fetch id
        # Actually lets fetch id
        c_row = await db.fetchrow("SELECT id FROM content WHERE title = $1", item['title'])
        if not c_row: continue
        c_id = c_row['id']

        # Create Embedding
        if offline:
            vector = [random.random() for _ in range(embedding_dim)]
            model = "synthetic"
        else:
            # We skip real embedding here to avoid API costs during seed unless configured?
            # The prompt says: "add --offline-demo flag... that seeds... synthetic embeddings"
            # If not offline, we might want real ones. But let's assume this script is mostly for demo setup.
            # If user wants real embeddings, they should run ingestion.
            # We will generate synthetic if offline, else we try to call API (or just skip).
            # Let's default to synthetic for safety unless specified, but prompt asked for flag.
            from src.utils.openai_client import openai_client
            try:
                vector = await openai_client.get_embedding(item['text'])
                model = openai_client.embedding_model
            except Exception as e:
                print(f"Failed to get embedding for {item['title']}: {e}")
                continue

        await db.execute("""
            INSERT INTO embeddings (content_id, model, vector, dimension)
            VALUES ($1, $2, $3, $4)
        """, c_id, model, str(vector), len(vector))
        print(f"Seeded content: {item['title']}")

    # Initialize Progress
    await db.execute("""
        INSERT INTO user_progress (user_id, current_week, current_topics)
        VALUES ($1, 1, '{"python", "variables"}')
    """, user_id)

    print("Seeding complete.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline-demo", action="store_true", help="Use synthetic embeddings and data")
    args = parser.parse_args()

    if args.offline_demo:
        os.environ["OFFLINE_MODE"] = "true"

    asyncio.run(seed(args.offline_demo))
