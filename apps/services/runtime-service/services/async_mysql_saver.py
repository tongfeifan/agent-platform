"""异步 MySQL Checkpointer 包装器

解决问题：
- LangGraph 官方的 AIOMySQLSaver.from_conn_string() 返回 async context manager
- 我们的 agent 实例需要长期持有 checkpointer，不能每次请求都重新连接
- 需要一个包装器来管理连接生命周期

用法：
    # 创建（会自动连接）
    saver = await AsyncMySQLSaverWrapper.create(database_url)
    
    # 首次使用需要 setup
    await saver.setup()
    
    # 正常使用（传给 LangGraph）
    graph = builder.compile(checkpointer=saver)
    
    # 程序退出时关闭
    await saver.close()
"""

from __future__ import annotations

import asyncio
import logging
import urllib.parse
from collections.abc import AsyncIterator, Sequence
from typing import Any

import aiomysql
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import (
    ChannelVersions,
    Checkpoint,
    CheckpointMetadata,
    CheckpointTuple,
)
from langgraph.checkpoint.mysql.aio_base import BaseAsyncMySQLSaver
from langgraph.checkpoint.serde.base import SerializerProtocol

logger = logging.getLogger(__name__)


class AsyncMySQLSaverWrapper(BaseAsyncMySQLSaver[aiomysql.Connection, aiomysql.DictCursor]):
    """异步 MySQL Checkpointer 包装器
    
    继承自 LangGraph 的 BaseAsyncMySQLSaver，提供：
    - 手动连接管理（不依赖 async context manager）
    - 连接池支持（可选）
    - 优雅关闭
    """
    
    _pool: aiomysql.Pool | None = None
    _conn: aiomysql.Connection | None = None
    _conn_string: str = ""
    _use_pool: bool = False
    
    def __init__(
        self,
        conn: aiomysql.Connection,
        serde: SerializerProtocol | None = None,
    ) -> None:
        """初始化（不要直接调用，使用 create() 类方法）"""
        super().__init__(conn=conn, serde=serde)
        self._conn = conn
    
    @staticmethod
    def parse_conn_string(conn_string: str) -> dict[str, Any]:
        """解析 MySQL 连接字符串
        
        支持格式：
        - mysql://user:password@host:port/database
        - mysql://user:password@host/database?unix_socket=/path/to/socket
        """
        parsed = urllib.parse.urlparse(conn_string)
        params_as_dict = dict(urllib.parse.parse_qsl(parsed.query))
        
        return {
            "host": parsed.hostname or "localhost",
            "user": parsed.username,
            "password": parsed.password or "",
            "db": parsed.path[1:] or None,
            "port": parsed.port or 3306,
            "unix_socket": params_as_dict.get("unix_socket"),
        }
    
    @classmethod
    async def create(
        cls,
        conn_string: str,
        *,
        serde: SerializerProtocol | None = None,
        use_pool: bool = False,
        pool_size: int = 5,
    ) -> "AsyncMySQLSaverWrapper":
        """创建异步 MySQL Saver 实例
        
        Args:
            conn_string: MySQL 连接字符串
            serde: 序列化协议（可选）
            use_pool: 是否使用连接池
            pool_size: 连接池大小（仅当 use_pool=True 时有效）
            
        Returns:
            AsyncMySQLSaverWrapper 实例
            
        Example:
            saver = await AsyncMySQLSaverWrapper.create(
                "mysql://user:password@localhost:3306/database"
            )
            await saver.setup()
        """
        conn_params = cls.parse_conn_string(conn_string)
        
        if use_pool:
            # 使用连接池
            pool = await aiomysql.create_pool(
                **conn_params,
                autocommit=True,
                minsize=1,
                maxsize=pool_size,
            )
            conn = await pool.acquire()
            instance = cls(conn=conn, serde=serde)
            instance._pool = pool
            instance._use_pool = True
        else:
            # 单连接模式
            conn = await aiomysql.connect(
                **conn_params,
                autocommit=True,
            )
            instance = cls(conn=conn, serde=serde)
        
        instance._conn_string = conn_string
        logger.info(f"Created AsyncMySQLSaverWrapper (pool={use_pool})")
        return instance
    
    async def close(self) -> None:
        """关闭连接
        
        应在程序退出时调用
        """
        try:
            if self._use_pool and self._pool:
                if self._conn:
                    self._pool.release(self._conn)
                self._pool.close()
                await self._pool.wait_closed()
                logger.info("Closed MySQL connection pool")
            elif self._conn:
                self._conn.close()
                logger.info("Closed MySQL connection")
        except Exception as e:
            logger.warning(f"Error closing MySQL connection: {e}")
        finally:
            self._conn = None
            self._pool = None
    
    async def ensure_connected(self) -> None:
        """确保连接有效，如果断开则重连"""
        if self._conn is None:
            raise RuntimeError("Connection not initialized. Use create() to create instance.")
        
        # 检查连接是否有效
        try:
            # 简单的 ping 测试
            async with self._conn.cursor() as cur:
                await cur.execute("SELECT 1")
                await cur.fetchone()
        except Exception:
            # 连接断开，尝试重连
            logger.warning("MySQL connection lost, attempting to reconnect...")
            conn_params = self.parse_conn_string(self._conn_string)
            
            if self._use_pool and self._pool:
                self._conn = await self._pool.acquire()
            else:
                self._conn = await aiomysql.connect(
                    **conn_params,
                    autocommit=True,
                )
            
            # 更新父类的 conn 引用
            self.conn = self._conn
            logger.info("MySQL connection restored")
    
    @staticmethod
    def _get_cursor_from_connection(conn: aiomysql.Connection) -> aiomysql.DictCursor:
        """获取字典游标"""
        return conn.cursor(aiomysql.DictCursor)
    
    # 以下方法继承自 BaseAsyncMySQLSaver，已经实现了异步版本：
    # - aget_tuple
    # - alist  
    # - aput
    # - aput_writes
    # - setup (异步)
    
    def get_next_version(self, current: int | None, channel: str | None = None) -> int:
        """获取下一个版本号
        
        这是 LangGraph checkpointer 接口要求的方法
        """
        return (current or 0) + 1


# 全局实例管理
_global_async_saver: AsyncMySQLSaverWrapper | None = None
_saver_lock = asyncio.Lock()


async def get_async_mysql_saver(
    conn_string: str,
    *,
    use_pool: bool = False,
) -> AsyncMySQLSaverWrapper:
    """获取全局异步 MySQL Saver 实例（单例模式）
    
    Args:
        conn_string: MySQL 连接字符串
        use_pool: 是否使用连接池
        
    Returns:
        AsyncMySQLSaverWrapper 实例
    """
    global _global_async_saver
    
    async with _saver_lock:
        if _global_async_saver is None:
            _global_async_saver = await AsyncMySQLSaverWrapper.create(
                conn_string,
                use_pool=use_pool,
            )
            # 首次创建时执行 setup
            try:
                await _global_async_saver.setup()
            except Exception:
                # 表可能已存在
                pass
        else:
            # 确保连接有效
            await _global_async_saver.ensure_connected()
    
    return _global_async_saver


async def close_async_mysql_saver() -> None:
    """关闭全局异步 MySQL Saver 实例
    
    应在程序退出时调用
    """
    global _global_async_saver
    
    async with _saver_lock:
        if _global_async_saver is not None:
            await _global_async_saver.close()
            _global_async_saver = None


__all__ = [
    "AsyncMySQLSaverWrapper",
    "get_async_mysql_saver",
    "close_async_mysql_saver",
]

