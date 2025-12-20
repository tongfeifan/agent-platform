import os
import threading
import time
from collections import OrderedDict
from typing import Any, Optional


class AgentInstanceCache:
    """智能体实例缓存（本地内存，线程安全）"""
    
    def __init__(self, max_size: int = 100, ttl_seconds: Optional[int] = None):
        """
        初始化缓存
        
        Args:
            max_size: 最大缓存数量（LRU 淘汰）
            ttl_seconds: 缓存过期时间（秒），None 表示不过期
        """
        self._cache: OrderedDict[int, tuple[Any, float]] = OrderedDict()
        self._lock = threading.RLock()
        self._max_size = max_size
        self._ttl_seconds = ttl_seconds
    
    def get(self, agent_id: int) -> Optional[Any]:
        """获取缓存的 Agent 实例"""
        with self._lock:
            if agent_id not in self._cache:
                return None
            
            instance, timestamp = self._cache[agent_id]
            
            # 检查是否过期
            if self._ttl_seconds is not None:
                if time.time() - timestamp > self._ttl_seconds:
                    del self._cache[agent_id]
                    return None
            
            # 移动到末尾（LRU）
            self._cache.move_to_end(agent_id)
            return instance
    
    def set(self, agent_id: int, instance: Any) -> None:
        """设置缓存的 Agent 实例"""
        with self._lock:
            timestamp = time.time()
            
            # 如果已存在，先删除
            if agent_id in self._cache:
                del self._cache[agent_id]
            
            # 如果超过最大大小，删除最旧的
            while len(self._cache) >= self._max_size:
                self._cache.popitem(last=False)
            
            # 添加新实例
            self._cache[agent_id] = (instance, timestamp)
            self._cache.move_to_end(agent_id)
    
    def invalidate(self, agent_id: int) -> None:
        """使特定智能体的缓存失效"""
        with self._lock:
            if agent_id in self._cache:
                del self._cache[agent_id]
    
    def clear(self) -> None:
        """清空所有缓存"""
        with self._lock:
            self._cache.clear()
    
    def size(self) -> int:
        """获取当前缓存大小"""
        with self._lock:
            return len(self._cache)


# 全局缓存实例
_global_cache: Optional[AgentInstanceCache] = None
_cache_lock = threading.Lock()


def get_cache() -> AgentInstanceCache:
    """获取全局缓存实例（单例模式）"""
    global _global_cache
    if _global_cache is None:
        with _cache_lock:
            if _global_cache is None:
                max_size = int(os.getenv("AGENT_CACHE_MAX_SIZE", "100"))
                ttl_seconds = os.getenv("AGENT_CACHE_TTL_SECONDS")
                ttl = int(ttl_seconds) if ttl_seconds else None
                _global_cache = AgentInstanceCache(max_size=max_size, ttl_seconds=ttl)
    return _global_cache

