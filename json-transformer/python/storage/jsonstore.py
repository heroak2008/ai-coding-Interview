"""JSON 数据存储层

封装 JSON 文件读取和转换操作。已完整实现，无需修改。
"""

import json
import re
from copy import deepcopy
from pathlib import Path
from typing import Any

from models.transform import FlattenOptions, TransformResult, TransformStats


class JsonStore:
    """JSON 数据存储"""

    def __init__(self, file_path: str):
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"JSON file not found: {file_path}")
        self._path = path
        self._data: Any = None

    def load(self) -> Any:
        """加载 JSON 文件。"""
        if self._data is not None:
            return self._data
        with open(self._path, "r", encoding="utf-8") as f:
            self._data = json.load(f)
        return self._data

    def resolve_path(self, obj: Any, path: str) -> Any:
        """按点号路径访问嵌套字段。路径不存在返回 None。"""
        keys = path.split(".")
        current = obj
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None
        return current

    def parse_condition(self, where_str: str) -> list[tuple[str, str, Any]]:
        """解析过滤条件字符串。
        
        格式: "field=value,field!=value"
        返回: [(field, operator, value), ...]
        值类型自动推断：数字转为 int/float，否则保留字符串。
        
        注意：条件匹配逻辑（遍历数组、逐条判断）需在命令层实现，
        存储层仅负责解析条件字符串。
        """
        conditions = []
        if not where_str:
            return conditions

        for part in where_str.split(","):
            part = part.strip()
            if "!=" in part:
                field, value = part.split("!=", 1)
                conditions.append((field.strip(), "!=", self.infer_type(value.strip())))
            elif "=" in part:
                field, value = part.split("=", 1)
                conditions.append((field.strip(), "=", self.infer_type(value.strip())))
        return conditions

    def flatten_object(self, obj: Any, options: FlattenOptions | None = None) -> dict:
        """将嵌套对象扁平化。
        
        separator: 键分隔符，默认 "."
        max_depth: 最大展开深度，None 表示全展开
        """
        if options is None:
            options = FlattenOptions()

        result = {}
        self._flatten_recursive(obj, "", options.separator, options.max_depth, 0, result)
        return result

    def merge_objects(self, obj1: Any, obj2: Any) -> dict:
        """合并两个对象。file2 覆盖 file1 同名键（覆盖策略）。"""
        if not isinstance(obj1, dict) or not isinstance(obj2, dict):
            if isinstance(obj2, dict):
                return deepcopy(obj2)
            return deepcopy(obj1)
        result = deepcopy(obj1)
        for key, value in obj2.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self.merge_objects(result[key], value)
            else:
                result[key] = deepcopy(value)
        return result

    @staticmethod
    def infer_type(value: str) -> Any:
        """自动推断值类型。公开方法，命令层可直接调用。"""
        try:
            return int(value)
        except ValueError:
            pass
        try:
            return float(value)
        except ValueError:
            pass
        return value

    def _flatten_recursive(self, obj: Any, prefix: str, separator: str,
                           max_depth: int | None, current_depth: int, result: dict):
        """递归扁平化。"""
        if isinstance(obj, dict):
            if max_depth is not None and current_depth >= max_depth:
                if prefix:
                    result[prefix] = obj
                else:
                    for k, v in obj.items():
                        result[k] = v
                return
            for key, value in obj.items():
                new_key = f"{prefix}{separator}{key}" if prefix else key
                self._flatten_recursive(value, new_key, separator, max_depth, current_depth + 1, result)
        else:
            result[prefix] = obj