from pydantic import BaseModel


class AuthVerifyRequest(BaseModel):
    token: str


class AuthVerifyResponse(BaseModel):
    user_id: str
    email: str


class AuthDevLoginRequest(BaseModel):
    email: str
    password: str = "dev-password"


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
