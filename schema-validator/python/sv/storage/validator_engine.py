"""校验引擎 — 类型强转、错误收集（非短路）、嵌套路径、optional 语义。

核心函数：
    - validate(schema, data): 校验数据，返回 ValidationResult。


设计说明：
    - validate() 收集所有错误后返回，不短路。调用者可一次看到全部问题。
    - 类型强转：FieldDef(expected_type=int) 对字符串 "25" 自动 int() 转型，
      转型失败才报类型错误。
    - optional 语义：可选字段缺失时填充 default，不报错；值为 None 时跳过校验。
    - 嵌套 Schema：FieldDef(nested_schema=...) 递归校验，
      错误路径为 "address.city" 而非 "city"。
      路径拼接请调用 _build_nested_path(parent, child) 辅助函数。
"""

from sv.models import validators as _validators
from sv.models.schema import (
    FieldDef,
    Schema,
    ValidationError,
    ValidationResult,
)
from sv.storage._internal import _build_nested_path, _flatten_errors


def _coerce_type(value, expected_type):
    """尝试类型强转。返回 (coerced_value, error_message)。

    成功: (converted_value, "")
    失败: (original_value, error_message)

    宽松策略：未知 expected_type 原样返回不报错。
    """
    if expected_type is int:
        if type(value) is int:
            return value, ""
        if type(value) is float:
            if value.is_integer():
                return int(value), ""
            return value, f"cannot coerce float '{value}' to int"
        if type(value) is bool:
            return value, ""
        if isinstance(value, str):
            try:
                return int(value), ""
            except (ValueError, TypeError):
                return value, f"cannot coerce string '{value}' to int"
        return value, f"expected int, got {type(value).__name__}"
    if expected_type is float:
        if type(value) is float:
            return value, ""
        if type(value) is int:
            return float(value), ""
        if type(value) is bool:
            return float(value), ""
        if isinstance(value, str):
            try:
                return float(value), ""
            except (ValueError, TypeError):
                return value, f"cannot coerce string '{value}' to float"
        return value, f"expected float, got {type(value).__name__}"
    if expected_type is bool:
        if type(value) is bool:
            return value, ""
        if isinstance(value, str):
            lower = value.lower()
            if lower in ("true", "1"):
                return True, ""
            if lower in ("false", "0"):
                return False, ""
            return value, f"cannot coerce string '{value}' to bool"
        return value, f"expected bool, got {type(value).__name__}"
    if expected_type is str:
        if isinstance(value, str):
            return value, ""
        return value, f"expected str, got {type(value).__name__}"
    if expected_type is list:
        if isinstance(value, list):
            return value, ""
        return value, f"expected list, got {type(value).__name__}"
    if expected_type is dict:
        if isinstance(value, dict):
            return value, ""
        return value, f"expected dict, got {type(value).__name__}"
    return value, ""


def validate(schema, data):
    """校验数据 against Schema。收集所有错误（非短路）。

    Args:
        schema: Schema 实例。
        data: 待校验的字典数据。

    Returns:
        ValidationResult: 合法时 is_valid=True 及强转后的 data；
        非法时 is_valid=False 及全部错误。
    """
    errors: list = []
    result_data = {}

    errors.append(ValidationError(
        field_path="_root",
        rule="not_implemented",
        message="Validate() not implemented"
       ))
    return ValidationResult(is_valid=False, data=result_data, errors=errors)
