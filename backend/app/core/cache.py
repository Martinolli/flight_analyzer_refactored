import redis
from app.core.config import settings
from typing import Optional
import json

# Redis client
redis_client = redis.Redis(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    db=settings.REDIS_DB,
    decode_responses=True
)

def get_cache(key: str) -> Optional[str]:
    """Retrieve value from cache."""
    return redis_client.get(key)

def set_cache(key: str, value: str, ttl: int = None):
    """Store value in cache with optional TTL."""
    if ttl:
        redis_client.setex(key, ttl, value)
    else:
        redis_client.set(key, value)

def delete_cache(key: str):
    """Delete key from cache."""
    redis_client.delete(key)

def cache_statistics(file_id: str, stats: dict, ttl: int = 3600):
    """Cache statistical analysis results."""
    key = f"stats:{file_id}"
    set_cache(key, json.dumps(stats), ttl)

def get_cached_statistics(file_id: str) -> Optional[dict]:
    """Retrieve cached statistics."""
    key = f"stats:{file_id}"
    cached = get_cache(key)
    return json.loads(cached) if cached else None