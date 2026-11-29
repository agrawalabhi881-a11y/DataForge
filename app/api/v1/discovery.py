from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.constants import DOMAINS
from app.core.security import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.discovery import DiscoverySourceOut
from app.services import discovery_service

router = APIRouter(prefix="/discovery", tags=["Data Discovery"])


@router.get(
    "/sources",
    response_model=list[DiscoverySourceOut],
    summary="Discover registered data sources",
)
def get_discovery_sources(
    domain: str | None = Query(default=None),
    search: str | None = Query(default=None, min_length=1, max_length=100),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if domain is not None and domain not in DOMAINS:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported domain. Allowed domains: {', '.join(DOMAINS)}",
        )

    return discovery_service.list_sources(
        db,
        domain=domain,
        search=search,
        limit=limit,
        offset=offset,
    )
