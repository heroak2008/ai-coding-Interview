"""领域数据模型 — Schema / FieldDef / ValidationResult / ValidationError / ValidatorFn。

本模块定义声明式校验 SDK 的核心领域对象，不含任何校验执行逻辑。
校验引擎位于 sv.storage.validator_engine，内置校验器位于 sv.models.validators。
"""

from typing import Any, Callable, NamedTuple, Optional


class ValidationError:
    """单个校验错误。

    Attributes:
        field_path: 错误字段的路径，嵌套时为 "parent.child" 形式。
        rule: 触发错误的规则名（如 "required"、"type"、"min_len(1)"）。
        message: 人类可读的错误描述。
    """

    __slots__ = ("field_path", "rule", "message")

    def __init__(self, field_path: str, rule: str, message: str):
        self.field_path = field_path
        self.rule = rule
        self.message = message

    def __repr__(self) -> str:
        return (
            f"ValidationError(field_path={self.field_path!r}, "
            f"rule={self.rule!r}, message={self.message!r})"
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ValidationError):
            return NotImplemented
        return (
            self.field_path == other.field_path
            and self.rule == other.rule
            and self.message == other.message
        )


class ValidationResult:
    """校验结果。

    Attributes:
        is_valid: 数据是否合法。
        data: 强转后的数据（合法时为完整数据，非法时为部分强转数据）。
        errors: 全部错误列表（非短路收集）。
    """

    __slots__ = ("is_valid", "data", "errors")

    def __init__(self, is_valid: bool, data: dict, errors: list):
        self.is_valid = is_valid
        self.data = data
        self.errors = errors

    def __repr__(self) -> str:
        return (
            f"ValidationResult(is_valid={self.is_valid}, "
            f"data={self.data!r}, errors={self.errors!r})"
        )


class ValidatorFn(NamedTuple):
    """校验函数类型。

    fn 接收一个值，返回 (是否合法, 失败消息) 二元组：
        - 合法: (True, "")
        - 非法: (False, "失败消息")
    """

    fn: Callable[[Any], tuple]
    name: str


class FieldDef:
    """字段定义（不可变值对象）。

    描述单个字段的约束规则，初始化后属性不再变化。

    Attributes:
        expected_type: 期望的 Python 类型对象（如 str、int、float、bool、list）。
        validators: 校验函数列表，默认为空列表。
        optional: 是否可选（缺失不报错），默认为 False。
        default: 可选字段的默认值，默认为 None。
        nested_schema: 嵌套对象的 Schema，默认为 None。
    """

    __slots__ = ("expected_type", "validators", "optional", "default", "nested_schema")

    def __init__(
        self,
        expected_type: type,
        validators: Optional[list] = None,
        optional: bool = False,
        default: Any = None,
        nested_schema: Optional["Schema"] = None,
    ):
        self.expected_type = expected_type
        self.validators = validators if validators is not None else []
        self.optional = optional
        self.default = default
        self.nested_schema = nested_schema

    def __repr__(self) -> str:
        return (
            f"FieldDef(expected_type={self.expected_type.__name__}, "
            f"validators={len(self.validators)} rule(s), optional={self.optional}, "
            f"default={self.default!r}, nested_schema={'yes' if self.nested_schema else 'no'})"
        )



class Schema:
    """数据校验 Schema（不可变定义）。

    Schema 是一份"数据应该长什么样"的声明，由多个字段定义组成，
    不包含任何数据本身。

    Attributes:
        fields: 字段名到字段定义的映射。
        name: Schema 名称，可选。
    """

    __slots__ = ("fields", "name")

    def __init__(self, fields: dict, name: Optional[str] = None):
        self.fields = {}
        self.name = name

    def __repr__(self) -> str:
        return f"Schema(name={self.name!r}, fields={list(self.fields.keys())!r})"

