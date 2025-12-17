from typing import Generic, TypeVar, Type

from sqlalchemy.orm import Session

from packages.common.repositories.base import BaseRepository

RepositoryType = TypeVar("RepositoryType", bound=BaseRepository)


class BaseService(Generic[RepositoryType]):
    """基础 Service 类，提供业务逻辑层的基础功能"""

    def __init__(self, repository: RepositoryType):
        self.repository = repository

