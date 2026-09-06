"""内置校验器。

每个校验器工厂函数返回一个 ValidatorFn 实例，其 fn 接收值并返回 (bool, str) 二元组：
    - 合法: (True, "")
    - 非法: (False, "失败消息")
"""

import re

from sv.models.schema import ValidatorFn

_EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


def _to_float(value):
    """将数值类型转为 float，成功返回 (float, True)，失败返回 (0.0, False)。"""
    if type(value) is float:
        return value, True
    if type(value) is int:
        return float(value), True
    if type(value) is bool:
        return float(value), True
    return 0.0, False


def min_len(n: int) -> ValidatorFn:
    """最小长度校验（适用于 str / list）。"""
    def _fn(value):
        if isinstance(value, (str, list, tuple)):
            length = len(value)
            if length < n:
                return False, f"length {length} is less than minimum {n}"
            return True, ""
        return False, "value has no length"
    return ValidatorFn(fn=_fn, name=f"min_len({n})")


def max_len(n: int) -> ValidatorFn:
    """最大长度校验（适用于 str / list）。"""
    def _fn(value):
        if isinstance(value, (str, list, tuple)):
            length = len(value)
            if length > n:
                return False, f"length {length} exceeds maximum {n}"
            return True, ""
        return False, "value has no length"
    return ValidatorFn(fn=_fn, name=f"max_len({n})")


def min_value(n: float) -> ValidatorFn:
    """最小值校验（适用于数值类型）。"""
    def _fn(value):
        f, ok = _to_float(value)
        if not ok:
            return False, "value is not numeric"
        if f < n:
            return False, f"value {f} is less than minimum {n}"
        return True, ""
    return ValidatorFn(fn=_fn, name=f"min_value({n})")


def max_value(n: float) -> ValidatorFn:
    """最大值校验（适用于数值类型）。"""
    def _fn(value):
        f, ok = _to_float(value)
        if not ok:
            return False, "value is not numeric"
        if f > n:
            return False, f"value {f} exceeds maximum {n}"
        return True, ""
    return ValidatorFn(fn=_fn, name=f"max_value({n})")


def email() -> ValidatorFn:
    """邮箱格式校验。"""
    def _fn(value):
        if not isinstance(value, str) or not _EMAIL_PATTERN.match(value):
            return False, f"'{value!r}' is not a valid email"
        return True, ""
    return ValidatorFn(fn=_fn, name="email")


def pattern(regex: str) -> ValidatorFn:
    """正则匹配校验。"""
    compiled = re.compile(regex)
    def _fn(value):
        if not isinstance(value, str) or not compiled.match(value):
            return False, f"'{value!r}' does not match pattern '{regex}'"
        return True, ""
    return ValidatorFn(fn=_fn, name=f"pattern({regex})")


def one_of(*choices) -> ValidatorFn:
    """枚举值校验。"""
    def _fn(value):
        for c in choices:
            if c == value:
                return True, ""
        return False, f"'{value!r}' is not one of {list(choices)!r}"
    return ValidatorFn(fn=_fn, name=f"one_of({list(choices)!r})")


def min_items(n: int) -> ValidatorFn:
    """最小元素数校验（适用于 list）。"""
    def _fn(value):
        if not isinstance(value, list):
            return False, "value is not a list"
        if len(value) < n:
            return False, f"items {len(value)} is less than minimum {n}"
        return True, ""
    return ValidatorFn(fn=_fn, name=f"min_items({n})")


def max_items(n: int) -> ValidatorFn:
    """最大元素数校验（适用于 list）。"""
    def _fn(value):
        if not isinstance(value, list):
            return False, "value is not a list"
        if len(value) > n:
            return False, f"items {len(value)} exceeds maximum {n}"
        return True, ""
    return ValidatorFn(fn=_fn, name=f"max_items({n})")

