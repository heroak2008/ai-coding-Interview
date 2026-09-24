"""内存短链存储层

提供完整的短链操作：创建（含短码生成与冲突检测）、解析（点击计数）、
TTL 过期、更新与删除，线程安全。已完整实现，无需修改。

测试支持：SHORTENER_SEED 环境变量可注入确定性短码起点（非负整数）。
设置后短码计数器从该值起步逐次 +1（base62 编码，字母在前数字在后），
短码序列可预期；未设置时默认 62^5（首个短码 baaaaa，保持 6 位）。
服务端另提供 PUT /__test__/seed 端点供 HTTP 验收测试在运行时重置起点。
"""

import os
import string
import threading
from datetime import datetime, timedelta, timezone

CODE_ALPHABET = string.ascii_letters + string.digits  # base62
CODE_LENGTH = 6
# 默认起点 62^5：保证默认序列首个短码即为 6 位（baaaaa）
DEFAULT_SEED = len(CODE_ALPHABET) ** (CODE_LENGTH - 1)


def _initial_counter() -> int:
    """短码计数器起点：SHORTENER_SEED 环境变量（非负整数），未设置用默认值。"""
    raw = os.environ.get("SHORTENER_SEED")
    if raw is None or raw == "":
        return DEFAULT_SEED
    try:
        seed = int(raw)
    except ValueError:
        return DEFAULT_SEED
    return seed if seed >= 0 else DEFAULT_SEED


def _encode_base62(value: int) -> str:
    """将非负整数编码为 base62 字符串（高位在前，0 编码为 "a"）。"""
    if value == 0:
        return CODE_ALPHABET[0]
    digits = []
    while value:
        value, remainder = divmod(value, len(CODE_ALPHABET))
        digits.append(CODE_ALPHABET[remainder])
    return "".join(reversed(digits))


class LinkStore:
    """内存短链存储 — 支持顺序短码生成、点击计数与 TTL 过期"""

    def __init__(self):
        self._data: dict[str, dict] = {}
        self._lock = threading.Lock()
        self._counter = _initial_counter()

    def create(
        self,
        url: str,
        custom_code: str | None = None,
        ttl_seconds: int | None = None,
    ) -> dict | None:
        """创建短链。返回完整条目；custom_code 已被占用（未过期）时返回 None。"""
        with self._lock:
            if custom_code is not None:
                existing = self._data.get(custom_code)
                if existing is not None and not self._is_expired(existing):
                    return None
                code = custom_code
            else:
                code = self._next_code()
            entry = self._new_entry(code, url, custom_code is not None, ttl_seconds)
            self._data[code] = entry
            return dict(entry)

    def resolve(self, code: str) -> str | None:
        """解析短码：点击数 +1 并返回原始 URL。不存在或已过期返回 None。"""
        with self._lock:
            entry = self._data.get(code)
            if entry is None:
                return None
            if self._is_expired(entry):
                del self._data[code]
                return None
            entry["clicks"] += 1
            return entry["url"]

    def get(self, code: str) -> dict | None:
        """获取完整条目（不增加点击数）。不存在或已过期返回 None。

        当路由层需要返回完整 LinkItem 时，应使用本方法，
        不要直接访问 _data 私有属性（会绕过锁并耦合内部结构）。
        """
        with self._lock:
            entry = self._data.get(code)
            if entry is None:
                return None
            if self._is_expired(entry):
                del self._data[code]
                return None
            return dict(entry)

    def update(
        self,
        code: str,
        url: str | None = None,
        ttl_seconds: int | None = None,
    ) -> dict | None:
        """更新原始 URL 或 TTL（部分更新）。返回更新后的完整条目；不存在返回 None。

        created_at 保持不变；传入 ttl_seconds 时基于当前时间重算 expires_at。
        """
        with self._lock:
            entry = self._data.get(code)
            if entry is None:
                return None
            if self._is_expired(entry):
                del self._data[code]
                return None
            if url is not None:
                entry["url"] = url
            if ttl_seconds is not None:
                entry["ttl_seconds"] = ttl_seconds
                entry["expires_at"] = (
                    datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
                ).isoformat()
            return dict(entry)

    def delete(self, code: str) -> bool:
        """删除短链。返回 True 表示存在，False 表示不存在。"""
        with self._lock:
            if code in self._data:
                del self._data[code]
                return True
            return False

    def list(self) -> list[dict]:
        """列出所有未过期的短链条目。"""
        with self._lock:
            expired = [c for c, e in self._data.items() if self._is_expired(e)]
            for c in expired:
                del self._data[c]
            return [dict(e) for e in self._data.values()]

    def exists(self, code: str) -> bool:
        """检查短码是否存在（未过期）。"""
        return self.get(code) is not None

    def reseed(self, seed: int | None = None) -> int:
        """重置短码计数器起点（供 PUT /__test__/seed 测试端点使用）。

        seed 为 None 时恢复 SHORTENER_SEED 环境变量/默认起点。返回重置后的起点。
        """
        with self._lock:
            self._counter = _initial_counter() if seed is None else int(seed)
            return self._counter

    def flush(self) -> None:
        """清空所有短链。"""
        with self._lock:
            self._data.clear()

    def _next_code(self) -> str:
        """生成下一个顺序短码（调用方需持有锁）。"""
        code = _encode_base62(self._counter)
        self._counter += 1
        return code

    @staticmethod
    def _new_entry(
        code: str, url: str, custom: bool, ttl_seconds: int | None
    ) -> dict:
        now = datetime.now(timezone.utc)
        return {
            "code": code,
            "url": url,
            "custom": custom,
            "clicks": 0,
            "ttl_seconds": ttl_seconds,
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(seconds=ttl_seconds)).isoformat()
            if ttl_seconds is not None
            else None,
        }

    @staticmethod
    def _is_expired(entry: dict) -> bool:
        """检查条目是否过期。"""
        expires_at = entry.get("expires_at")
        if expires_at is None:
            return False
        return datetime.fromisoformat(expires_at) < datetime.now(timezone.utc)


# 全局存储实例
store = LinkStore()
