
import diskcache
import functools
import hashlib
import json
from config import config
from utils.logger import get_logger

log = get_logger("cache")
_cache = diskcache.Cache(config.CACHE_DIR)


def cache_result(ttl: int = 1800, key_prefix: str = ""):
    """
    Decorator: caches function return value on disk for `ttl` seconds.
    Cache key = prefix + sha256(args + kwargs).
    """
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            raw = f"{key_prefix}:{fn.__name__}:{args}:{sorted(kwargs.items())}"
            key = hashlib.sha256(raw.encode()).hexdigest()
            if key in _cache:
                log.debug("Cache HIT  → %s", key[:12])
                return _cache[key]
            result = fn(*args, **kwargs)
            _cache.set(key, result, expire=ttl)
            log.debug("Cache MISS → %s (stored %ds)", key[:12], ttl)
            return result
        return wrapper
    return decorator


def invalidate_all():
    _cache.clear()
    log.info("Cache cleared")


def cache_stats() -> dict:
    return {"size": len(_cache), "volume_bytes": _cache.volume()}
