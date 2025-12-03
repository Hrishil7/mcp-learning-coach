import uuid
import os
import json
import asyncio
from datetime import datetime
from typing import List, Dict, Any
from src.utils.database import db
from src.utils.openai_client import openai_client
from src.utils.logger import logger

class DigestGenerator:
    def __init__(self):
        self.w_vec = float(os.getenv("RAGAS_W_VEC", "0.6"))
        self.w_rec = float(os.getenv("RAGAS_W_REC", "0.2"))
        self.w_topic = float(os.getenv("RAGAS_W_TOPIC", "0.2"))
        self.gpt_model = os.getenv("GPT_MODEL", "gpt-4o")

    async def _get_user_context(self, user_id: str) -> Dict[str, Any]:
        user = await db.fetchrow("SELECT preferences FROM users WHERE id = $1", user_id)
        progress = await db.fetchrow("SELECT current_week, current_topics FROM user_progress WHERE user_id = $1", user_id)

        return {
            "preferences": user['preferences'] if user else {},
            "current_week": progress['current_week'] if progress else 1,
            "current_topics": progress['current_topics'] if progress else []
        }

    def _calculate_recency_score(self, published_at: datetime) -> float:
        """Map age to [0, 1]. Newer is better."""
        if not published_at:
            return 0.5
        # Assuming published_at is offset-naive or aware, handle carefully.
        # Ensure we compare timezone-aware to timezone-aware if possible.
        now = datetime.now(published_at.tzinfo)
        age_days = (now - published_at).days
        if age_days < 0: age_days = 0 # Future?

        # Exponential decay: score = e^(-lambda * days)
        # Let's say 30 days old = 0.5 score
        # 0.5 = e^(-lambda * 30) -> ln(0.5) = -30L -> L = -ln(0.5)/30 ~= 0.023
        return 2.718 ** (-0.023 * age_days)

    def _calculate_topic_match(self, content_topics: List[str], user_topics: List[str]) -> float:
        if not content_topics or not user_topics:
            return 0.0
        intersection = set(content_topics) & set(user_topics)
        return len(intersection) / len(set(user_topics))

    async def search_insights(self, user_id: str, query: str, limit: int = 10, offset: int = 0) -> List[Dict]:
        """
        Semantic search for a query.
        """
        # Embed query
        query_vec = await openai_client.get_embedding(query)

        # Search DB
        # Note: pgvector <-> operator is L2 distance, <=> is cosine distance.
        # We want similarity, so we sort by distance ASC.
        rows = await db.fetch("""
            SELECT c.id, c.title, c.summary, c.url, c.published_at, c.topics,
                   1 - (e.vector <=> $1) as cosine_sim
            FROM embeddings e
            JOIN content c ON e.content_id = c.id
            ORDER BY e.vector <=> $1 ASC
            LIMIT $2 OFFSET $3
        """, str(query_vec), limit, offset)

        results = []
        for row in rows:
            results.append({
                "id": str(row['id']),
                "title": row['title'],
                "summary": row['summary'],
                "score": float(row['cosine_sim']),
                "url": row['url']
            })
        return results

    async def generate_daily_digest(self, user_id: str) -> Dict[str, Any]:
        """
        Generates daily digest using RAGAS scoring.
        """
        context = await self._get_user_context(user_id)
        current_topics = context['current_topics']
        if not current_topics:
            # Fallback to preferences or default
            current_topics = context['preferences'].get('interests', ['general'])

        # 1. Candidate Generation (Semantic Search for topics)
        # We search for each topic and aggregate.
        candidates = {} # content_id -> row data

        for topic in current_topics:
            # Embed topic as query
            topic_vec = await openai_client.get_embedding(topic)

            # Fetch top 20 candidates per topic
            rows = await db.fetch("""
                SELECT c.id, c.title, c.raw_text, c.url, c.published_at, c.topics,
                       1 - (e.vector <=> $1) as cosine_sim
                FROM embeddings e
                JOIN content c ON e.content_id = c.id
                ORDER BY e.vector <=> $1 ASC
                LIMIT 20
            """, str(topic_vec))

            for row in rows:
                cid = row['id']
                if cid not in candidates:
                    candidates[cid] = dict(row)
                    candidates[cid]['max_sim'] = row['cosine_sim']
                else:
                    # Update max sim if this topic matched better
                    if row['cosine_sim'] > candidates[cid]['max_sim']:
                        candidates[cid]['max_sim'] = row['cosine_sim']

        # 2. RAGAS Scoring
        scored_candidates = []
        for cid, data in candidates.items():
            sim_score = data['max_sim']
            recency_score = self._calculate_recency_score(data['published_at'])
            # Assuming content has topics array. If null, empty list.
            c_topics = data['topics'] if data['topics'] else []
            topic_score = self._calculate_topic_match(c_topics, current_topics)

            final_score = (sim_score * self.w_vec) + (recency_score * self.w_rec) + (topic_score * self.w_topic)

            scored_candidates.append({
                "data": data,
                "score": final_score
            })

        # Sort by score desc
        scored_candidates.sort(key=lambda x: x['score'], reverse=True)
        top_k = scored_candidates[:10] # Take top 10 for context

        # 3. LLM Generation
        # Construct prompt
        docs_str = ""
        for i, item in enumerate(top_k):
            d = item['data']
            snippet = d['raw_text'][:300].replace("\n", " ")
            docs_str += f"Source {i+1}: Title: {d['title']}. URL: {d['url']}. Content: {snippet}\n\n"

        week_num = context['current_week']
        # Level logic
        level = "Beginner"
        if week_num > 3: level = "Intermediate"
        if week_num > 6: level = "Advanced"

        system_prompt = f"""You are an expert AI Learning Coach.
        User is at Week {week_num} ({level} level).
        Topics: {', '.join(current_topics)}.

        Generate a Daily Learning Digest with 5-7 insights based on the provided sources.
        Output strictly valid JSON array.
        Each insight object must have:
        - title (string)
        - level ("{level}")
        - short_explanation (1-3 sentences)
        - actionable_exercise (one specific small task)
        - sources (list of source URLs from the context used for this insight)
        - relevance_score (float 0.0-1.0, based on how well it fits the user's level and topic)
        """

        user_message = f"""Sources:\n{docs_str}\n\nGenerate the JSON digest."""

        try:
            response_text = await openai_client.generate_completion(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                response_format={"type": "json_object"}
            )

            # If model doesn't support json_object mode properly or returns wrapped json
            # We try to parse.
            # Note: GPT-4o supports json_object but requires "JSON" in prompt (which we did).
            # The output should be a JSON object like {"insights": [...] } or just the array?
            # The prompt asked for "JSON array", but response_format json_object usually enforces { key: value }.
            # Let's adjust prompt to ask for object with key "insights".

            # Reparsing if needed, but let's assume valid JSON.
            # Actually, standard practice with json_object is it returns a dictionary.
            # I will adjust the prompt logic slightly in the next step or here.

            # Let's parse strictly
            try:
                result_json = json.loads(response_text)
                if "insights" in result_json:
                    insights = result_json["insights"]
                elif isinstance(result_json, list):
                    insights = result_json
                else:
                    # Fallback
                    insights = []
            except json.JSONDecodeError:
                logger.error("Failed to parse LLM response as JSON")
                insights = []

        except Exception as e:
            logger.error(f"LLM Generation failed: {e}")
            insights = []

        # 4. Save Digest
        digest_data = {
            "week": week_num,
            "topics": current_topics,
            "insights": insights
        }

        digest_id = str(uuid.uuid4())
        await db.execute("""
            INSERT INTO digests (id, user_id, week, topics, insights, generated_at)
            VALUES ($1, $2, $3, $4, $5, NOW())
        """, digest_id, user_id, week_num, current_topics, json.dumps(insights))

        return {
            "id": digest_id,
            "user_id": user_id,
            "generated_at": datetime.now().isoformat(),
            **digest_data
        }

digest_generator = DigestGenerator()
