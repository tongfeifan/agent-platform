from datetime import datetime
from typing import Any

from pydantic import BaseModel as PydanticBaseModel, ConfigDict


class BaseSchema(PydanticBaseModel):
    """基础 Schema 类"""

    model_config = ConfigDict(from_attributes=True)


class BaseResponseSchema(BaseSchema):
    """基础响应 Schema"""

    id: int
    created_at: datetime
    updated_at: datetime

