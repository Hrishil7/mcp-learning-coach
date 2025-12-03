import pytest
from src.rag.digest_generator import DigestGenerator
from datetime import datetime, timedelta

def test_recency_score():
    dg = DigestGenerator()
    now = datetime.now()

    score_now = dg._calculate_recency_score(now)
    score_old = dg._calculate_recency_score(now - timedelta(days=30))

    assert score_now > score_old
    assert 0.0 <= score_now <= 1.0

def test_topic_match():
    dg = DigestGenerator()
    score = dg._calculate_topic_match(["python", "ai"], ["python", "web"])
    # 1 match / 2 user topics = 0.5
    assert score == 0.5

    score_zero = dg._calculate_topic_match(["java"], ["python"])
    assert score_zero == 0.0
