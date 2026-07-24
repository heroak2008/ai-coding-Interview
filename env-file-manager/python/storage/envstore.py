"""环境变量文件存储层

封装 .env 文件读取、解析和操作逻辑。已完整实现，无需修改。
"""

from collections import OrderedDict
from pathlib import Path

from models.env import EnvEntry, EnvDiff, MergeResult, ValidationError, ValidationResult


class EnvStore:
    """环境变量数据存储"""

    def __init__(self, file_path: str):
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        self._path = path
        self._entries: list[EnvEntry] | None = None

    def load(self) -> list[EnvEntry]:
        """加载并解析 .env 文件。"""
        if self._entries is not None:
            return self._entries

        self._entries = []
        with open(self._path, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                line = line.rstrip("\n")
                entry = self.parse_line(line, line_num)
                if entry is not None:
                    self._entries.append(entry)
        return self._entries

    def parse_line(self, line: str, line_number: int = 0) -> EnvEntry | None:
        """解析单行 .env 内容。
        
        支持格式:
        - KEY=VALUE
        - KEY="VALUE WITH SPACES"
        - KEY='VALUE WITH SPACES'
        - # 注释行 → 返回 None
        - 空行 → 返回 None
        """
        stripped = line.strip()

        if not stripped or stripped.startswith("#"):
            return None

        if "=" not in stripped:
            return None

        key, _, value = stripped.partition("=")
        key = key.strip()

        if not key:
            return None

        is_quoted = False
        if (value.startswith('"') and value.endswith('"')) or \
           (value.startswith("'") and value.endswith("'")):
            if len(value) >= 2:
                value = value[1:-1]
                is_quoted = True

        return EnvEntry(
            key=key,
            value=value,
            is_quoted=is_quoted,
            line_number=line_number,
        )

    def diff(self, other: "EnvStore") -> list[EnvDiff]:
        """比较两个 .env 文件的差异。"""
        entries1 = {e.key: e for e in self.load()}
        entries2 = {e.key: e for e in other.load()}

        diffs = []
        all_keys = set(entries1.keys()) | set(entries2.keys())

        for key in sorted(all_keys):
            in1 = key in entries1
            in2 = key in entries2

            if in1 and not in2:
                diffs.append(EnvDiff(key=key, type="removed", old_value=entries1[key].value))
            elif not in1 and in2:
                diffs.append(EnvDiff(key=key, type="added", new_value=entries2[key].value))
            elif entries1[key].value != entries2[key].value:
                diffs.append(EnvDiff(
                    key=key, type="changed",
                    old_value=entries1[key].value,
                    new_value=entries2[key].value,
                ))

        return diffs

    def merge(self, other: "EnvStore", strategy: str = "overwrite") -> MergeResult:
        """合并两个 .env 文件。
        
        strategy:
        - "overwrite": file2 覆盖 file1 同名键
        - "skip": 保留 file1 同名键
        """
        entries1 = OrderedDict((e.key, e) for e in self.load())
        entries2 = OrderedDict((e.key, e) for e in other.load())

        merged = OrderedDict(entries1)
        conflicts = []

        for key, entry in entries2.items():
            if key in merged:
                if strategy == "overwrite":
                    merged[key] = entry
                conflicts.append({
                    "key": key,
                    "file1_value": entries1[key].value,
                    "file2_value": entry.value,
                })
            else:
                merged[key] = entry

        merged_entries = list(merged.values())
        return MergeResult(merged_entries=merged_entries, conflicts=conflicts)

    def validate_entries(self) -> ValidationResult:
        """校验 .env 文件格式合法性。
        
        检查项:
        - 无 = 号的行
        - 空键名（=value）
        - 重复键
        """
        errors = []
        seen_keys: dict[str, int] = {}
        raw_lines: list[str] = []

        with open(self._path, "r", encoding="utf-8") as f:
            raw_lines = f.readlines()

        for line_num, line in enumerate(raw_lines, 1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue

            if "=" not in stripped:
                errors.append(ValidationError(line=line_num, message="Line has no '=' sign"))
                continue

            key = stripped.split("=", 1)[0].strip()
            if not key:
                errors.append(ValidationError(line=line_num, message="Empty key name"))
                continue

            if key in seen_keys:
                errors.append(ValidationError(
                    line=line_num,
                    message=f"Duplicate key '{key}' (first defined at line {seen_keys[key]})",
                ))
            else:
                seen_keys[key] = line_num

        return ValidationResult(valid=len(errors) == 0, errors=errors)