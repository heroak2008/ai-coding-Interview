"""测试辅助工具

提供 FastAPI TestClient，可直接在测试中使用。
"""

import pytest
from fastapi.testclient import TestClient

from main import app
from storage.store import store


@pytest.fixture(autouse=True)
def reset_store():
    """每个测试前清空存储"""
    store._items.clear()
    yield
    store._items.clear()


@pytest.fixture
def client():
    """返回 FastAPI TestClient 实例"""
    return TestClient(app)
