from typing import Generic, TypeVar, Type, Optional, List

from sqlalchemy.orm import Session

from packages.common.models.base import BaseModel

ModelType = TypeVar("ModelType", bound=BaseModel)


class BaseRepository(Generic[ModelType]):
    """基础 Repository 类，提供通用的数据库操作方法"""

    def __init__(self, model: Type[ModelType], db: Session):
        self.model = model
        self.db = db

    def get(self, id: int) -> Optional[ModelType]:
        """根据 ID 获取记录"""
        return self.db.query(self.model).filter(self.model.id == id).first()

    def get_all(self, skip: int = 0, limit: int = 100) -> List[ModelType]:
        """获取所有记录（支持分页）"""
        return self.db.query(self.model).offset(skip).limit(limit).all()

    def create(self, *, commit: bool = True, **kwargs) -> ModelType:
        """创建新记录"""
        instance = self.model(**kwargs)
        self.db.add(instance)
        if commit:
            self.db.commit()
        else:
            self.db.flush()
        self.db.refresh(instance)
        return instance

    def update(self, id: int, *, commit: bool = True, **kwargs) -> Optional[ModelType]:
        """更新记录"""
        instance = self.get(id)
        if instance:
            for key, value in kwargs.items():
                setattr(instance, key, value)
            if commit:
                self.db.commit()
            else:
                self.db.flush()
            self.db.refresh(instance)
        return instance

    def delete(self, id: int, *, commit: bool = True) -> bool:
        """删除记录"""
        instance = self.get(id)
        if instance:
            self.db.delete(instance)
            if commit:
                self.db.commit()
            else:
                self.db.flush()
            return True
        return False
