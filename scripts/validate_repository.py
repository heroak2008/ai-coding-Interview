"""Validate repository metadata and challenge layout."""

from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "challenges.json"
REQUIRED_ROOT_FILES = (
    "README.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "面试官指南.md",
)
SUPPORTED_SCHEMA_VERSION = 1
ALLOWED_TYPES = {
    "agent",
    "algorithm",
    "cli",
    "communication",
    "incremental-cli",
    "parser-cli",
    "rest-api",
    "sdk",
}
ALLOWED_SCORING = {
    "isolated-level-black-box",
    "offline-mock-scoring",
    "static-and-black-box",
    "static-and-hidden-acceptance",
    "test-suite",
}
ALLOWED_DIFFICULTY = {
    "starter",
    "easy",
    "medium",
    "hard",
    "expert",
}
# challenges.json 的 languages 默认按同名子目录解析（python/、nodejs/、java/…）。
# 个别题目的实现目录不与语言同名（如 rent-agent 的 Python 实现在 agent/），
# 在此登记例外，保持 manifest 本身只用标准语言名。
LANGUAGE_DIRECTORY_OVERRIDES = {
    "rent-agent": {"python": "agent"},
}
# 判定“仓库根目录下哪一级目录是一道题”：含题目说明.md 或 auto-judgement/
# 子目录即视为题目目录。mock-interviews、tools、scripts 等目录不满足该判据。
CHALLENGE_SENTINELS = ("题目说明.md", "auto-judgement")
# 备选题库：已有题目形态但尚未完成质量基线化（三档模拟校准、评分口径、
# 面试官资产隔离），未注册进 challenges.json，启用前需先完成基线化。
NON_CHALLENGE_ROOT_DIRS = (
    "mock-interviews",
    "env-file-manager",
    "event-scheduler",
    "inventory-manager",
    "json-transformer",
    "log-parser",
    "schedule-checker",
    "secondhand-market",
    "syllabus-parser",
    "expense-tracker",
)
# 面试官资产所在路径：这些路径允许包含敏感内容，其余的题目内 .md 视为候选人可见。
# 题目说明.md、FEATURES.md、README.md、进阶扩展.md 等会随候选包分发，
# 不得出现植入 BUG 的位置/机制/修复答案（面试官专用.md 等文档承载）。
INTERVIEWER_PATH_MARKERS = ("面试官专用", "面试官指南", "面试官文件", "auto-judgement")
# 候选人可见文档中出现这些强特征词即视为泄露。
LEAK_PATTERNS = (
    "面试官专用",
    "面试官注记",
    "面试官追问",
    "面试官检查方式",
    "植入",
    "暴露用例",
    "参考修复",
    "预置 Bug",
    "预置缺陷",
)


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)


def resolve_repository_path(relative_path: str) -> Path | None:
    candidate = Path(relative_path)
    if candidate.is_absolute() or any(part in ("", ".", "..") for part in candidate.parts):
        return None
    resolved = (ROOT / candidate).resolve()
    return resolved if resolved.is_relative_to(ROOT) else None


def main() -> int:
    errors = 0

    for filename in REQUIRED_ROOT_FILES:
        if not (ROOT / filename).is_file():
            fail(f"missing root file: {filename}")
            errors += 1

    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        fail(f"cannot read {MANIFEST.name}: {error}")
        return 1

    challenges = data.get("challenges")
    if data.get("schema_version") != SUPPORTED_SCHEMA_VERSION:
        fail(
            "unsupported schema_version: "
            f"{data.get('schema_version')!r}; expected {SUPPORTED_SCHEMA_VERSION}"
        )
        errors += 1
    if not isinstance(challenges, list) or not challenges:
        fail("challenges must be a non-empty list")
        return 1

    seen_ids: set[str] = set()
    seen_paths: set[str] = set()
    for challenge in challenges:
        challenge_id = challenge.get("id")
        relative_path = challenge.get("path")
        languages = challenge.get("languages")
        challenge_type = challenge.get("type")
        scoring = challenge.get("scoring")
        difficulty = challenge.get("difficulty")

        if not isinstance(challenge_id, str) or not challenge_id:
            fail(f"invalid challenge id: {challenge_id!r}")
            errors += 1
            continue
        if challenge_id in seen_ids:
            fail(f"duplicate challenge id: {challenge_id}")
            errors += 1
        seen_ids.add(challenge_id)

        if challenge_type not in ALLOWED_TYPES:
            fail(f"{challenge_id}: unsupported type {challenge_type!r}")
            errors += 1
        if scoring not in ALLOWED_SCORING:
            fail(f"{challenge_id}: unsupported scoring {scoring!r}")
            errors += 1
        if difficulty not in ALLOWED_DIFFICULTY:
            fail(f"{challenge_id}: unsupported difficulty {difficulty!r}")
            errors += 1

        if not isinstance(relative_path, str) or not relative_path:
            fail(f"{challenge_id}: invalid path")
            errors += 1
            continue
        if relative_path in seen_paths:
            fail(f"duplicate challenge path: {relative_path}")
            errors += 1
        seen_paths.add(relative_path)

        challenge_root = resolve_repository_path(relative_path)
        if challenge_root is None:
            fail(f"{challenge_id}: path escapes repository: {relative_path}")
            errors += 1
            continue
        if not challenge_root.is_dir():
            fail(f"{challenge_id}: missing directory {relative_path}")
            errors += 1
            continue

        if not isinstance(languages, list) or not languages:
            fail(f"{challenge_id}: languages must be a non-empty list")
            errors += 1
            continue
        overrides = LANGUAGE_DIRECTORY_OVERRIDES.get(challenge_id, {})
        for language in languages:
            language_path = Path(language) if isinstance(language, str) else None
            valid_name = (
                language_path is not None
                and not language_path.is_absolute()
                and len(language_path.parts) == 1
                and language not in ("", ".", "..")
            )
            directory = overrides.get(language, language)
            if not valid_name or not (challenge_root / directory).is_dir():
                fail(f"{challenge_id}: missing language directory {language!r}")
                errors += 1

    errors += check_unregistered_challenges(seen_paths)
    errors += check_candidate_document_leaks(seen_paths)

    if errors:
        fail(f"repository validation failed with {errors} error(s)")
        return 1

    print(f"Validated {len(challenges)} challenge families.")
    return 0


def check_candidate_document_leaks(registered_paths: set[str]) -> int:
    """Fail when candidate-visible documents mention interviewer-only details.

    只扫描注册题目的目录。面试官文档（面试官专用.md / 面试官指南.md /
    面试官文件/ / auto-judgement/）路径允许出现敏感词；其余 .md 视为候选人
    可见（题目说明.md、FEATURES.md、README.md、进阶扩展.md 等会随候选包
    分发），命中 LEAK_PATTERNS 即报错。
    """
    errors = 0
    for relative_path in sorted(registered_paths):
        challenge_root = ROOT / relative_path
        for doc in sorted(challenge_root.rglob("*.md")):
            relative_doc = doc.relative_to(ROOT).as_posix()
            if any(marker in relative_doc for marker in INTERVIEWER_PATH_MARKERS):
                continue
            try:
                text = doc.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as error:
                fail(f"cannot read {relative_doc}: {error}")
                errors += 1
                continue
            for pattern in LEAK_PATTERNS:
                if pattern in text:
                    fail(
                        f"candidate-visible document leaks interviewer content: "
                        f"{relative_doc} contains {pattern!r}"
                    )
                    errors += 1
    return errors


def check_unregistered_challenges(registered_paths: set[str]) -> int:
    """Fail when a top-level directory looks like a challenge but is unregistered."""
    errors = 0
    for entry in sorted(ROOT.iterdir()):
        if not entry.is_dir() or entry.name.startswith("."):
            continue
        if entry.name in NON_CHALLENGE_ROOT_DIRS:
            continue
        looks_like_challenge = any(
            (entry / sentinel).exists() for sentinel in CHALLENGE_SENTINELS
        )
        if looks_like_challenge and entry.name not in registered_paths:
            fail(f"unregistered challenge directory: {entry.name} "
                 f"(contains {' or '.join(CHALLENGE_SENTINELS)} but is not in challenges.json)")
            errors += 1
    return errors


if __name__ == "__main__":
    raise SystemExit(main())
