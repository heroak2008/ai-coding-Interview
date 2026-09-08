# -*- coding: utf-8 -*-
"""会话状态存储：内存 dict + 锁 + TTL；新建会话时触发房源数据重置。"""
import threading
import time
TTL_SECONDS = 2 * 3600
def new_state(session_id):
    return {
        "session_id": session_id,
        "slots": {},          # 合并后的全量 QuerySpec
        "sort": None,         # {"by":..., "order":...}
        "last_results": [],   # 上次查询的全部命中（紧凑条目）
        "total_hits": 0,
        "rented": [],         # 已租房源 id
        "platforms_used": [],  # 本轮实际查询的平台
        "shown": 0,            # more 轮已展示条数
        "created": time.time(),
        "last_access": time.time(),
    }
class SessionStore(object):
    """线程安全的会话存储。on_create 回调用于新会话时重置房源数据。"""
    def __init__(self, on_create=None):
        self._lock = threading.Lock()
        self._sessions = {}
        self._on_create = on_create or (lambda sid: None)
    def get_or_create(self, session_id):
        with self._lock:
            self._cleanup_locked()
            st = self._sessions.get(session_id)
            if st is None:
                st = new_state(session_id)
                self._sessions[session_id] = st
                is_new = True
            else:
                is_new = False
            st["last_access"] = time.time()
        if is_new:
            try:
                self._on_create(session_id)
            except Exception:
                pass  # 重置失败不阻塞会话
        return st
    def _cleanup_locked(self):
        now = time.time()
        stale = [sid for sid, st in self._sessions.items()
                 if now - st["last_access"] > TTL_SECONDS]
        for sid in stale:
            del self._sessions[sid]