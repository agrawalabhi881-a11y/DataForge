from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DiscoverySourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    platform: str
    source_url: str
    dataset_identifier: str | None = None
    domain: str
    license_info: str | None = None
    license_status: str
    access_conditions: str | None = None
    source_metadata: dict
    created_at: datetime
