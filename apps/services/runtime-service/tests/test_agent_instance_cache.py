import time
import pytest
from services.agent_instance_cache import AgentInstanceCache, get_cache


class TestAgentInstanceCache:
    """AgentInstanceCache 单元测试"""

    def test_cache_get_set(self):
        """测试缓存的基本设置和获取"""
        cache = AgentInstanceCache(max_size=10)
        
        # 设置缓存
        cache.set(1, "instance1")
        cache.set(2, "instance2")
        
        # 获取缓存
        assert cache.get(1) == "instance1"
        assert cache.get(2) == "instance2"
        assert cache.get(3) is None

    def test_cache_lru_eviction(self):
        """测试 LRU 淘汰策略"""
        cache = AgentInstanceCache(max_size=3)
        
        # 添加3个实例
        cache.set(1, "instance1")
        cache.set(2, "instance2")
        cache.set(3, "instance3")
        
        # 访问第一个，使其成为最近使用的
        cache.get(1)
        
        # 添加第4个，应该淘汰最旧的（2）
        cache.set(4, "instance4")
        
        assert cache.get(1) == "instance1"  # 应该还在
        assert cache.get(2) is None  # 应该被淘汰
        assert cache.get(3) == "instance3"
        assert cache.get(4) == "instance4"

    def test_cache_invalidate(self):
        """测试使特定缓存失效"""
        cache = AgentInstanceCache(max_size=10)
        
        cache.set(1, "instance1")
        cache.set(2, "instance2")
        
        # 使缓存失效
        cache.invalidate(1)
        
        assert cache.get(1) is None
        assert cache.get(2) == "instance2"

    def test_cache_clear(self):
        """测试清空所有缓存"""
        cache = AgentInstanceCache(max_size=10)
        
        cache.set(1, "instance1")
        cache.set(2, "instance2")
        cache.set(3, "instance3")
        
        assert cache.size() == 3
        
        cache.clear()
        
        assert cache.size() == 0
        assert cache.get(1) is None
        assert cache.get(2) is None
        assert cache.get(3) is None

    def test_cache_size(self):
        """测试获取缓存大小"""
        cache = AgentInstanceCache(max_size=10)
        
        assert cache.size() == 0
        
        cache.set(1, "instance1")
        assert cache.size() == 1
        
        cache.set(2, "instance2")
        assert cache.size() == 2
        
        cache.invalidate(1)
        assert cache.size() == 1

    def test_cache_update_existing(self):
        """测试更新已存在的缓存项"""
        cache = AgentInstanceCache(max_size=10)
        
        cache.set(1, "instance1")
        assert cache.get(1) == "instance1"
        
        # 更新同一个键
        cache.set(1, "instance1_updated")
        assert cache.get(1) == "instance1_updated"
        assert cache.size() == 1  # 大小应该不变

    def test_cache_ttl_expiration(self):
        """测试 TTL 过期"""
        cache = AgentInstanceCache(max_size=10, ttl_seconds=1)
        
        cache.set(1, "instance1")
        assert cache.get(1) == "instance1"
        
        # 等待过期
        time.sleep(1.1)
        
        # 应该返回 None
        assert cache.get(1) is None

    def test_cache_ttl_no_expiration(self):
        """测试 TTL 为 None 时不过期"""
        cache = AgentInstanceCache(max_size=10, ttl_seconds=None)
        
        cache.set(1, "instance1")
        
        # 等待一段时间
        time.sleep(0.5)
        
        # 应该仍然存在
        assert cache.get(1) == "instance1"

    def test_cache_thread_safety(self):
        """测试线程安全性"""
        import threading
        
        cache = AgentInstanceCache(max_size=100)
        results: list[bool] = []
        
        def worker(agent_id: int):
            """工作线程：设置和获取缓存"""
            cache.set(agent_id, f"instance{agent_id}")
            result = cache.get(agent_id) == f"instance{agent_id}"
            results.append(result)
        
        # 创建多个线程
        threads = []
        for i in range(10):
            t = threading.Thread(target=worker, args=(i,))
            threads.append(t)
            t.start()
        
        # 等待所有线程完成
        for t in threads:
            t.join()
        
        # 验证所有操作都成功
        assert len(results) == 10
        assert all(results)
        assert cache.size() == 10


class TestGetCache:
    """get_cache 函数测试"""

    def test_get_cache_singleton(self):
        """测试 get_cache 返回单例"""
        # 重置全局缓存（通过重新导入模块）
        import importlib
        import services.agent_instance_cache as cache_module
        cache_module._global_cache = None
        
        cache1 = get_cache()
        cache2 = get_cache()
        
        # 应该是同一个实例
        assert cache1 is cache2

    def test_get_cache_with_env_vars(self, monkeypatch):
        """测试 get_cache 使用环境变量"""
        import importlib
        import services.agent_instance_cache as cache_module
        
        # 重置全局缓存
        cache_module._global_cache = None
        
        # 设置环境变量
        monkeypatch.setenv("AGENT_CACHE_MAX_SIZE", "50")
        monkeypatch.setenv("AGENT_CACHE_TTL_SECONDS", "300")
        
        # 重新导入以读取环境变量
        importlib.reload(cache_module)
        
        cache = cache_module.get_cache()
        
        assert cache._max_size == 50
        assert cache._ttl_seconds == 300

