from typing import Literal

from pydantic import BaseModel, Field


class FeedbackCreate(BaseModel):
    category: Literal["bug", "feature_request", "general", "other"]
    message: str = Field(min_length=10, max_length=5000)
