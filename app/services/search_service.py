from typing import List
from sqlalchemy.orm import Session
from app.db.repositories.event_repo import get_event
from app.db.repositories.hotel_repo import list_hotels
from app.schemas.search import SearchQuery, SearchResultItem
from app.services.travel_time import estimate_seconds_by_mode
from app.utils.cache import get_redis
from app.utils.distance_cache import (
    ensure_event_distances,
    get_distances,
    split_membership,
    promote_to_accurate,
)

ALLOWED_MODES = {"walking", "driving", "public_transport"}
ALLOWED_SORT = {"travel_time", "distance", "price"}


def search_hotels(session: Session, params: SearchQuery) \
        -> List[SearchResultItem]:
    # Validate modes/sort_by against fixed sets
    modes = list(params.modes) if params.modes else list(ALLOWED_MODES)
    if any(m not in ALLOWED_MODES for m in modes):
        raise ValueError("invalid modes")
    if params.sort_by not in ALLOWED_SORT:
        raise ValueError("invalid sort_by")

    ev = get_event(session, params.event_id)
    if not ev:
        raise LookupError("event not found")

    hotels = list_hotels(session)
    if not hotels:
        raise LookupError("no hotels in vicinity")

    r = get_redis()

    # REPLACEMENT
    # Use event.enddate (if present on the model) to set EXPIREAT;
    # otherwise sliding TTL.
    ensure_event_distances(
        r,
        ev.eventID,
        ev.latitude,
        ev.longitude,
        hotels,
        event_end=getattr(ev, "enddate", None),
    )

    all_ids = [h.hotelID for h in hotels]
    dmap = get_distances(r, ev.eventID, all_ids)

    in_radius_ids = [hid for hid, d in dmap.items() if d <= params.radius_km]
    if not in_radius_ids:
        raise LookupError("no hotels in vicinity")

    acc_ids, hav_ids = split_membership(r, ev.eventID, in_radius_ids)

    # REPLACEMENT (EXTERNAL API):
    # Today: promote using Haversine-only (no external calls).
    # Future: call matrix/directions API here,
    # store authoritative values, then promote.
    promote_to_accurate(
        r, ev.eventID, hav_ids, event_end=getattr(ev, "enddate", None)
    )
    acc_ids = acc_ids + hav_ids

    id_to_hotel = {h.hotelID: h for h in hotels}
    results: List[SearchResultItem] = []
    for hid in acc_ids:
        h = id_to_hotel[hid]
        d_km = round(dmap[hid], 3)
        estimates = estimate_seconds_by_mode(session, dmap[hid])
        estimates = {m: estimates[m] for m in modes}
        results.append(
            SearchResultItem(
                hotelID=h.hotelID,
                latitude=h.latitude,
                longitude=h.longitude,
                distance_km=d_km,
                estimated_travel=estimates,
            )
        )

    if params.sort_by == "distance":
        results.sort(key=lambda x: x.distance_km)
    elif params.sort_by == "price":
        id_to_price = {h.hotelID: getattr(h, "price", None) for h in hotels}
        results.sort(
            key=lambda x: (
                id_to_price.get(x.hotelID) is None,
                (
                    id_to_price.get(x.hotelID)
                    if id_to_price.get(x.hotelID) is not None
                    else float("inf")
                ),
            )
        )
    else:  # "travel_time"
        results.sort(key=lambda x: min(x.estimated_travel.values()))

    start = params.offset
    end = params.offset + params.limit
    return results[start:end]
