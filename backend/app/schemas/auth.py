from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.schemas.common import UserOut

Username = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=3, max_length=20, pattern=r"^[A-Za-z0-9_]+$"),
]


class RegisterIn(BaseModel):
    username: Username = Field(description="3–20 letters, digits or underscore")
    password: str = Field(min_length=6, max_length=128)


class LoginIn(BaseModel):
    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]
    password: str = Field(min_length=1, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
