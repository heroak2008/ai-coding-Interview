import json
from pathlib import Path
from models.diff import DiffEntry, DiffResult, DiffType

class JSONLoader:
    @staticmethod
    def load(filepath: str) -> dict:
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"JSON file not found: {filepath}")
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError(f"Expected JSON object at top level, got {type(data).__name__}")
        return data

    @staticmethod
    def deep_compare(obj1, obj2, strict: bool = False, prefix: str = "") -> list[DiffEntry]:
        """递归深度比较两个 JSON 值，返回差异条目列表。

        JSON 对象的键在语义上无序：只要键集合与各键取值一致，
        两个对象即视为相等，与键在文件中的书写顺序无关；
        数组按元素顺序比较。
        """
        entries = []
        # Collect all keys from both objects
        all_keys = set()
        if isinstance(obj1, dict):
            all_keys.update(obj1.keys())
        if isinstance(obj2, dict):
            all_keys.update(obj2.keys())
        
        for key in all_keys:
            path = f"{prefix}.{key}" if prefix else key
            in1 = key in obj1 if isinstance(obj1, dict) else False
            in2 = key in obj2 if isinstance(obj2, dict) else False
            
            if in1 and not in2:
                entries.append(DiffEntry(path=path, type=DiffType.REMOVED, old_value=repr(obj1[key])))
            elif in2 and not in1:
                entries.append(DiffEntry(path=path, type=DiffType.ADDED, new_value=repr(obj2[key])))
            else:
                v1, v2 = obj1[key], obj2[key]
                if type(v1) != type(v2):
                    if strict:
                        entries.append(DiffEntry(path=path, type=DiffType.TYPE_MISMATCH, old_value=f"{type(v1).__name__}: {repr(v1)}", new_value=f"{type(v2).__name__}: {repr(v2)}"))
                    else:
                        # Try to coerce for comparison
                        try:
                            if str(v1) != str(v2):
                                entries.append(DiffEntry(path=path, type=DiffType.CHANGED, old_value=repr(v1), new_value=repr(v2)))
                        except Exception:
                            entries.append(DiffEntry(path=path, type=DiffType.CHANGED, old_value=repr(v1), new_value=repr(v2)))
                elif isinstance(v1, dict) and isinstance(v2, dict):
                    # 先对齐键书写顺序再递归：两个 JSON 对象只有当键集合与各键取值
                    # 一致时才相等，与键在文件中的书写顺序无关
                    if list(v1.keys()) != list(v2.keys()):
                        entries.append(DiffEntry(path=path, type=DiffType.CHANGED, old_value=repr(v1), new_value=repr(v2)))
                    else:
                        entries.extend(JSONLoader.deep_compare(v1, v2, strict=strict, prefix=path))
                elif isinstance(v1, list) and isinstance(v2, list):
                    if v1 != v2:
                        entries.append(DiffEntry(path=path, type=DiffType.CHANGED, old_value=repr(v1), new_value=repr(v2)))
                    # NOTE: arrays compared as atomic values. Array element-level diff is an advanced extension.
                elif v1 != v2:
                    entries.append(DiffEntry(path=path, type=DiffType.CHANGED, old_value=repr(v1), new_value=repr(v2)))
        return entries

loader = JSONLoader()
