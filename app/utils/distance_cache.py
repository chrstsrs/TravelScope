from typing import Iterable, Dict, Tuple, List, Optional
from datetime import datetime, timezone
from redis import Redis
from app.services.geo import haversine_km
from app.db.models.hotel import Hotel


# -------- Redis key helpers --------
def k_evt_meta(event_id: int) -> str:
    return f"evt:{event_id}:meta"


def k_evt_hash(event_id: int) -> str:
    return f"evt:{event_id}:distances"  # HASH hotelID -> distance_km


def k_evt_set_h(event_id: int) -> str:
    return f"evt:{event_id}:set:haversine"  # SET   hotelIDs (needs upgrade)


def k_evt_set_a(event_id: int) -> str:
    return f"evt:{event_id}:set:accurate"  # SET   hotelIDs (already promoted)


# Default sliding TTL when event end time is unknown (seconds)
DEFAULT_SLIDING_TTL = 24 * 60 * 60  # 24h


def _apply_sliding_ttl(r: Redis, event_id: int, ttl: int = DEFAULT_SLIDING_TTL) -> None:
    """Apply/refresh a sliding TTL to all event-scoped keys.
    # NOTE: When event.enddate becomes available, this will be replaced by absolute EXPIREAT (see apply_event_expiry).
    """
    r.expire(k_evt_hash(event_id), ttl)
    r.expire(k_evt_set_h(event_id), ttl)
    r.expire(k_evt_set_a(event_id), ttl)
    r.expire(k_evt_meta(event_id), ttl)


def apply_event_expiry(r: Redis, event_id: int, end_dt: Optional[datetime]) -> None:
    """Set absolute expiry for all event keys if end_dt is known.
    If end_dt is None, fall back to sliding TTL.
    # REPLACEMENT 1 (EVENT END DATE):
    # When your Event model provides `enddate` (UTC), pass it here and we will EXPIREAT all keys.
    """
    if end_dt is None:
        _apply_sliding_ttl(r, event_id)
        return
    # Normalize to UTC epoch seconds
    if end_dt.tzinfo is None:
        end_dt = end_dt.replace(tzinfo=timezone.utc)
    epoch = int(end_dt.timestamp())
    for key in (
        k_evt_hash(event_id),
        k_evt_set_h(event_id),
        k_evt_set_a(event_id),
        k_evt_meta(event_id),
    ):
        r.expireat(key, epoch)


def ensure_event_distances(
    r: Redis,
    event_id: int,
    ev_lat: float,
    ev_lon: float,
    hotels: Iterable[Hotel],
    *,
    event_end: Optional[datetime] = None,
) -> None:
    """Cold fill or extend Haversine distances for an event;
    all new hotels start in the Haversine set.
    Applies sliding TTL now; calls apply_event_expiry()
    so we can switch to EXPIREAT when event_end is provided.
    """
    known_h = r.smembers(k_evt_set_h(event_id))
    known_a = r.smembers(k_evt_set_a(event_id))
    known = set(known_h) | set(known_a)

    hash_key = k_evt_hash(event_id)
    is_cold = r.exists(hash_key) == 0

    pipe = r.pipeline(transaction=True)
    new_ids: List[str] = []

    for h in hotels:
        sid = str(h.hotelID)
        if is_cold or sid not in known:
            d_km = haversine_km(ev_lat, ev_lon, h.latitude, h.longitude)
            pipe.hset(hash_key, sid, f"{d_km:.9f}")
            new_ids.append(sid)

    if new_ids:
        # All newly computed hotels begin life in the Haversine set
        pipe.sadd(k_evt_set_h(event_id), *new_ids)

    if is_cold:
        pipe.hset(k_evt_meta(event_id), mapping={"cold_filled": "1"})

    pipe.execute()

    # Expiration policy
    if event_end is not None:
        apply_event_expiry(r, event_id, event_end)  # absolute EXPIREAT if known
    else:
        _apply_sliding_ttl(r, event_id)  # sliding TTL until end time is known


def get_distances(
    r: Redis, event_id: int, hotel_ids: Iterable[int]
) -> Dict[int, float]:
    ids = [str(hid) for hid in hotel_ids]
    vals = r.hmget(k_evt_hash(event_id), ids)
    out: Dict[int, float] = {}
    for sid, v in zip(ids, vals):
        if v is not None:
            out[int(sid)] = float(v)
    return out


def promote_to_accurate(
    r: Redis,
    event_id: int,
    hotel_ids: Iterable[int],
    *,
    event_end: Optional[datetime] = None,
) -> None:
    """Move hotels from the Haversine set to the Accurate set.
    REPLACEMENT 2 (EXTERNAL API):
    When an external matrix/directions API is available,
    do its calls BEFORE this promotion,
    store the authoritative distances/times,
    then move IDs from haversine -> accurate.
    """
    if not hotel_ids:
        return
    ids = [str(x) for x in hotel_ids]
    pipe = r.pipeline(transaction=True)
    pipe.srem(k_evt_set_h(event_id), *ids)
    pipe.sadd(k_evt_set_a(event_id), *ids)
    pipe.execute()

    # Apply expiry policy consistently after promotions
    if event_end is not None:
        apply_event_expiry(r, event_id, event_end)
    else:
        _apply_sliding_ttl(r, event_id)


def split_membership(
    r: Redis, event_id: int, hotel_ids: Iterable[int]
) -> Tuple[List[int], List[int]]:
    ids = [str(i) for i in hotel_ids]
    acc = r.smembers(k_evt_set_a(event_id))
    hav = r.smembers(k_evt_set_h(event_id))
    accurate, haversine = [], []
    acc_set, hav_set = set(acc), set(hav)
    for sid in ids:
        if sid in acc_set:
            accurate.append(int(sid))
        elif sid in hav_set:
            haversine.append(int(sid))
        else:
            # unknown -> treat as haversine by default
            haversine.append(int(sid))
    return accurate, haversine
