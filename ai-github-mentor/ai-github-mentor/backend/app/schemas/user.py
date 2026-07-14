from pydantic import BaseModel


class UserOut(BaseModel):
    id: str
    username: str
    avatar_url: str | None = None
    email: str | None = None

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
