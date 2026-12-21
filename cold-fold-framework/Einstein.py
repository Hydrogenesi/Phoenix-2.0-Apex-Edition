import logging
import os

import redis

log = logging.getLogger("coldfold")

# Connect to Redis (optional for now)
r = redis.Redis(
    host=os.getenv("REDIS_HOST", "redis"),
    port=6379,
    decode_responses=True,
    socket_connect_timeout=1,
    socket_timeout=1,
)

def cycle(payload):
    """Cold-Fold core operator.

    Each cycle is logged to Redis when Redis is reachable. Redis is
    optional: if it is down or absent the cycle still runs.
    """
    logged = True
    try:
        r.lpush("coldfold:cycles", str(payload))
    except redis.exceptions.RedisError as exc:
        logged = False
        log.warning("cycle not logged to Redis: %s", exc)
    return {"status": "ok", "payload": payload, "logged": logged}

if __name__ == "__main__":
    print("Cold-Fold Engine Online")
