from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str


def as_utc(value: datetime) -> datetime:
    """Treat a datetime without a timezone as UTC; convert others to UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
