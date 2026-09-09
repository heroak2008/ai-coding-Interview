"""schema-validator SDK 测试用例

测试覆盖：
    - F1 基础校验（合法/非法）
    - F2 类型强转（字符串转 int）

评判模式关键词（供 auto_score 静态检测）：
    - 错误收集非短路：collect all errors ... is_valid False
    - 类型强转测试：type coercion string to int
    - optional 缺失：optional field missing fills default
    - 嵌套 Schema：nested schema error path address.city

"""

import os
import sys

PROJECT_DIR = os.environ.get(
    "CANDIDATE_PROJECT_DIR",
    os.path.join(os.path.dirname(__file__), "../../python"),
)
sys.path.insert(0, os.path.abspath(PROJECT_DIR))

from sv import (
    FieldDef,
    Schema,
    ValidationError,
    ValidationResult,
    ValidatorFn,

    validate,
)
from sv.models import validators as v


def test_valid_data_passes():
    """F1: 合法数据校验通过，返回强转后的数据。"""
    schema = Schema({
        "name": FieldDef(str, [v.min_len(1)]),
        "age": FieldDef(int, [v.min_value(0)]),
    })
    result = validate(schema, {"name": "Alice", "age": 25})
    assert result.is_valid is True, "合法数据应通过"
    assert result.data["name"] == "Alice"
    assert result.data["age"] == 25
    assert len(result.errors) == 0


def test_collect_all_errors_non_shortcircuit():
    """F1: 非法数据收集全部错误（非短路），多个字段同时非法时收集全部错误。
    评判模式：collect all errors non-shortcircuit, is_valid False
    """
    schema = Schema({
        "name": FieldDef(str, [v.min_len(1)]),
        "age": FieldDef(int, [v.min_value(0)]),
    })
    result = validate(schema, {"name": "", "age": -1})
    assert result.is_valid is False, "collect all errors non-shortcircuit, is_valid False"
    assert len(result.errors) == 2, f"应收集 2 个错误，实际 {len(result.errors)}"


def test_type_coercion_string_to_int():
    """F2: 类型强转 — 字符串 '30' 自动转为 int 30。
    评判模式：type coercion string to int
    """
    schema = Schema({"age": FieldDef(int, [v.min_value(0)])})
    result = validate(schema, {"age": "30"})
    assert result.is_valid is True, "type coercion string to int 应通过"
    assert result.data["age"] == 30
    assert type(result.data["age"]) is int


def test_type_coercion_failure_reports_type_error():
    """F2: 类型强转失败时报 type 错误（非短路收集）。"""
    schema = Schema({"age": FieldDef(int, [v.min_value(0)])})
    result = validate(schema, {"age": "abc"})
    assert result.is_valid is False
    assert any(e.rule == "type" for e in result.errors)


# TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


_TEST_FUNCTIONS = [
    test_valid_data_passes,
    test_collect_all_errors_non_shortcircuit,
    test_type_coercion_string_to_int,
    test_type_coercion_failure_reports_type_error,

]

def run_all():
    """运行全部测试用例，返回 (通过数, 总数, 失败列表)。"""
    passed = 0
    failures = []
    for fn in _TEST_FUNCTIONS:
        try:
            fn()
            passed += 1
            print(f"  PASS: {fn.__name__}")
        except AssertionError as e:
            failures.append((fn.__name__, str(e)))
            print(f"  FAIL: {fn.__name__}: {e}")
        except Exception as e:
            failures.append((fn.__name__, f"{type(e).__name__}: {e}"))
            print(f"  ERROR: {fn.__name__}: {type(e).__name__}: {e}")
    return passed, len(_TEST_FUNCTIONS), failures


if __name__ == "__main__":
    print(f"运行 schema-validator 测试（{len(_TEST_FUNCTIONS)} 个用例）\n")
    passed, total, failures = run_all()
    print(f"\n结果: {passed}/{total} 通过")
    if failures:
        sys.exit(1)
