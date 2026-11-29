from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.constants import DOMAINS
from app.models.data_source import DataSource


def list_sources(
    db: Session,
    *,
    domain: str | None,
    search: str | None,
    limit: int,
    offset: int,
) -> list[DataSource]:
    stmt = select(DataSource)

    if domain:
        if domain not in DOMAINS:
            return []
        stmt = stmt.where(DataSource.domain == domain)

    if search:
        term = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                DataSource.name.ilike(term),
                DataSource.platform.ilike(term),
                DataSource.dataset_identifier.ilike(term),
            )
        )

    stmt = stmt.order_by(
        DataSource.created_at.desc(),
        DataSource.id.desc(),
    )

    return list(db.scalars(stmt.limit(limit).offset(offset)))
