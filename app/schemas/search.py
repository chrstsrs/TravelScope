from pydantic import BaseModel, Field, conlist
from typing import Dict, List, Optional


class SearchQuery(BaseModel):
    event_id: int = Field(..., ge=1)
    radius_km: float = Field(3.0, gt=0, le=50)
    modes: Optional[conlist(str, min_length=1)] = None
    sort_by: str = "travel_time"
    limit: int = Field(50, gt=0, le=1000)
    offset: int = Field(0, ge=0)


class SearchResultItem(BaseModel):
    hotelID: int
    latitude: float
    longitude: float
    distance_km: float
    estimated_travel: Dict[str, int]


class SearchResponse(BaseModel):
    data: List[SearchResultItem]
