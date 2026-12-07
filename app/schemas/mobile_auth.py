from pydantic import BaseModel, ConfigDict, Field

from app.schemas.user import UserOut


class MobileCodeExchange(BaseModel):
    code: str = Field(min_length=32, max_length=256)
    code_verifier: str = Field(min_length=43, max_length=128)


class MobileRefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=32, max_length=256)


class MobileLogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=32, max_length=256)


class MobileTokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int
    user: UserOut

    model_config = ConfigDict(from_attributes=True)
