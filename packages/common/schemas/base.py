from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel as PydanticBaseModel, ConfigDict, field_serializer


class BaseSchema(PydanticBaseModel):
    """基础 Schema 类"""

    model_config = ConfigDict(from_attributes=True)

    @field_serializer("*", when_used="json")
    def _serialize_datetime_assume_utc(self, value: Any):
        """Serialize datetimes with an explicit timezone.

        Many DB backends (or SQLAlchemy configs) return naive UTC datetimes; JS will parse
        timezone-less ISO strings as local time, causing an 8-hour offset in CN locales.
        """
        if isinstance(value, datetime):
            if value.tzinfo is None:
                return value.replace(tzinfo=timezone.utc).isoformat()
            return value.astimezone(timezone.utc).isoformat()
        return value


class BaseResponseSchema(BaseSchema):
    """基础响应 Schema"""

    id: int
    created_at: datetime
    updated_at: datetime
