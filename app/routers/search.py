from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.db.session import SessionLocal
from app.schemas.search import SearchQuery, SearchResponse
from app.services.search_service import search_hotels

router = APIRouter(prefix="/search", tags=["search"])

MISSING_INVALID_MSG = "Missing/invalid params."
NOT_FOUND_MSG = "Event not found, or no Hotels within vicinity."


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _normalize_modes(modes_param: Optional[List[str]]) -> Optional[List[str]]:
    if modes_param is None:
        return None
    out: list[str] = []
    for raw in modes_param:
        if not raw:
            continue
        for part in raw.split(","):
            part = part.strip()
            if part:
                out.append(part)
    return out or None


@router.get("", response_model=SearchResponse)
def search(
    event_id: int = Query(..., ge=1),
    radius_km: float = Query(3.0, gt=0, le=50),
    modes: Optional[List[str]] = Query(
        None,
        description="Supports repeated (?modes=a&modes=b) or "
                    "comma-separated (?modes=a,b).",
    ),
    sort_by: str = Query("travel_time"),
    limit: int = Query(50, gt=0, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    params = SearchQuery(
        event_id=event_id,
        radius_km=radius_km,
        modes=_normalize_modes(modes),
        sort_by=sort_by,
        limit=limit,
        offset=offset,
    )
    try:
        results = search_hotels(db, params)
    except ValueError:
        raise HTTPException(status_code=400, detail=MISSING_INVALID_MSG)
    except LookupError:
        raise HTTPException(status_code=404, detail=NOT_FOUND_MSG)
    return SearchResponse(data=results)
