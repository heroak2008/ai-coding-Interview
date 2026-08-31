"""使用示例 — 基础报告

运行: python main.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from sv import Schema, FieldDef, validators as v, validate


def main():
    user_schema = Schema({
        "name": FieldDef(str, [v.min_len(1), v.max_len(100)]),
        "age": FieldDef(int, [v.min_value(0), v.max_value(150)]),
        "email": FieldDef(str, [v.email()]),
        "tags": FieldDef(list, [v.min_items(1)], optional=True),
    }, name="UserSchema")

    print(f"Schema: {user_schema.name}")
    print(f"Fields: {list(user_schema.fields.keys())}")
    print()

    result1 = validate(user_schema, {"name": "Alice", "age": "25", "email": "alice@example.com"})
    print(f"Valid data:   is_valid={result1.is_valid}, data={result1.data}")
    for err in result1.errors:
        print(f"  - {err.field_path}: [{err.rule}] {err.message}")

    result2 = validate(user_schema, {"name": "", "age": -1, "email": "invalid"})
    print(f"Invalid data: is_valid={result2.is_valid}")
    for err in result2.errors:
        print(f"  - {err.field_path}: [{err.rule}] {err.message}")

    print()

if __name__ == "__main__":
    main()