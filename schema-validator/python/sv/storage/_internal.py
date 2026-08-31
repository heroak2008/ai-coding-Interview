"""内部工具模块 — 不对外导出。

提供深度合并、错误展平、安全 repr 三个工具函数，供校验引擎与 Schema 扩展使用。
本模块不在 sv/__init__.py 的 __all__ 中导出，以保持公共 API 边界清晰。
"""

from typing import Any


def _deep_merge(base: dict, extra: dict) -> dict:
    """深度合并两个字段字典，返回新字典。

    冲突时 extra 覆盖 base。不修改输入字典。

    Args:
        base: 基础字段字典。
        extra: 额外字段字典，优先级更高。

    Returns:
        合并后的新字典。
    """
    merged = dict(base)
    for key, value in extra.items():
        if (
            key in merged
            and isinstance(merged[key], dict)
            and isinstance(value, dict)
        ):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _flatten_errors(errors: list) -> list:
    """展平嵌套错误列表。

    将多层 list 展平为一维 ValidationError 列表。

    Args:
        errors: 可能含嵌套 list 的错误列表。

    Returns:
        展平后的一维列表。
    """
    flat = []
    for item in errors:
        if isinstance(item, list):
            flat.extend(_flatten_errors(item))
        else:
            flat.append(item)
    return flat


def _build_nested_path(parent: str, child: str) -> str:
    """拼接嵌套路径。

    用于递归校验嵌套 Schema 时构建字段路径。
    校验引擎在处理 FieldDef.nested_schema 时应调用本函数拼接路径。

    Args:
        parent: 父字段路径（可能已含 "."，如 "user.address"）。
        child: 子字段名。

    Returns:
        拼接后的完整路径。

    示例:
        _build_nested_path("address", "city") → "address.city"
    """
    if not parent:
        return child
    parts = parent.split(".")
    return f"{parts[0]}.{child}"


def _safe_repr(value: Any) -> str:
    """安全 repr，捕获 repr() 可能抛出的异常。

    Args:
        value: 任意值。

    Returns:
        值的字符串形式，repr 失败时返回占位字符串。
    """
    try:
        return repr(value)
    except Exception:
        try:
            return str(value)
        except Exception:
            return "<unreprable>"