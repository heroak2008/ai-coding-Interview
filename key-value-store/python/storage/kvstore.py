"""内存键值存储层

提供完整的键值操作，支持 TTL 过期和线程安全。已完整实现，无需修改。
"""

import threading
from datetime import datetime, timedelta, timezone


class KVStore:
    """内存键值存储 — 支持 TTL 过期"""

    def __init__(self):
        self._data: dict[str, dict] = {}
        self._lock = threading.Lock()

    def set(self, key: str, value: str, ttl_seconds: int | None = None) -> str:
        """存储键值对。返回 created_at ISO 字符串。"""
        now = datetime.now(timezone.utc)
        entry = {
            "value": value,
            "ttl_seconds": ttl_seconds,
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(seconds=ttl_seconds)).isoformat()
            if ttl_seconds is not None
            else None,
        }
        with self._lock:
            self._data[key] = entry
        return entry["created_at"]

    def get(self, key: str) -> str | None:
        """获取键值。过期返回 None。"""
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                return None
            if self._is_expired(entry):
                del self._data[key]
                return None
            return entry["value"]

    def get_entry(self, key: str) -> dict | None:
        """获取完整条目（value / ttl_seconds / created_at），过期返回 None。

        当路由层需要返回完整 KVItem 而不仅是 value 时，应使用本方法，
        不要直接访问 _data 私有属性（会绕过锁并耦合内部结构）。
        """
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                return None
            if self._is_expired(entry):
                del self._data[key]
                return None
            return {
                "value": entry["value"],
                "ttl_seconds": entry["ttl_seconds"],
                "created_at": entry["created_at"],
            }

    def delete(self, key: str) -> bool:
        """删除键。返回 True 表示存在，False 表示不存在。"""
        with self._lock:
            if key in self._data:
                del self._data[key]
                return True
            return False

    def keys(self, prefix: str | None = None) -> list[str]:
        """列出所有未过期的键，可选前缀过滤。"""
        with self._lock:
            # 先清理过期键
            expired = [k for k, v in self._data.items() if self._is_expired(v)]
            for k in expired:
                del self._data[k]

            result = list(self._data.keys())
            if prefix is not None:
                result = [k for k in result if k.startswith(prefix)]
            return result

    def exists(self, key: str) -> bool:
        """检查键是否存在（未过期）。"""
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                return False
            if self._is_expired(entry):
                del self._data[key]
                return False
            return True

    def flush(self) -> None:
        """清空所有键。"""
        with self._lock:
            self._data.clear()

    @staticmethod
    def _is_expired(entry: dict) -> bool:
        """检查条目是否过期。"""
        expires_at = entry.get("expires_at")
        if expires_at is None:
            return False
        return datetime.fromisoformat(expires_at) < datetime.now(timezone.utc)


# 全局存储实例
store = KVStore()
