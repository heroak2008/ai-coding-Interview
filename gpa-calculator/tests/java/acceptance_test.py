"""gpa-calculator tests (Java)

通过 mvn exec:java --script 模式在同一 JVM 内顺序执行命令。
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent.parent
JAVA_DIR = Path(
    os.environ.get("CANDIDATE_PROJECT_DIR", PROJECT_DIR / "java")
).resolve()


def _resolve_mvn():
    mvn_home = os.environ.get("MAVEN_HOME", "")
    if mvn_home:
        if os.name == "nt":
            candidate = os.path.join(mvn_home, "bin", "mvn.cmd")
        else:
            candidate = os.path.join(mvn_home, "bin", "mvn")
        if os.path.exists(candidate):
            return candidate
    return "mvn"


MVN_CMD = _resolve_mvn()


def _java_cmd(tool):
    """根据 JAVA_HOME 解析 java/javac 可执行文件路径。"""
    java_home = os.environ.get("JAVA_HOME", "")
    if java_home:
        suffix = ".exe" if os.name == "nt" else ""
        candidate = os.path.join(java_home, "bin", tool + suffix)
        if os.path.exists(candidate):
            return candidate
    return tool


def run_script(commands):
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
        for cmd in commands:
            f.write(cmd + "\n")
        script_path = f.name
    try:
        result = subprocess.run(
            [MVN_CMD, "exec:java", f"-Dexec.args=--script {script_path}"],
            capture_output=True, text=True, cwd=str(JAVA_DIR),
            encoding="utf-8", errors="replace", timeout=30,
        )
        return result
    finally:
        os.unlink(script_path)


def test_calc_gpa():
    result = run_script(['calc'])
    assert result.returncode == 0, f"calc 应返回 0，实际 {result.returncode}"
    assert result.stdout.strip() != "", "calc 应有输出"
    print("PASS: 用例 1 — calc 计算 GPA 正常工作")


def test_detail():
    result = run_script(['detail'])
    assert result.returncode == 0, f"detail 应返回 0，实际 {result.returncode}"
    assert result.stdout.strip() != "", "detail 应有输出"
    print("PASS: 用例 2 — detail 逐门课展示")


def test_retake_best_grade():
    verifier_code = (
        "package com.interview.gpa;\n\n"
        "import com.interview.gpa.storage.GPAStore;\n\n"
        "public class RetakeVerifier {\n"
        "    public static void main(String[] args) {\n"
        "        GPAStore store = new GPAStore();\n"
        "        store.addCourse(\"高数\", 4, \"B\", false, \"2024-Fall\");\n"
        "        store.addCourse(\"高数\", 4, \"A\", false, \"2025-Spring\");\n"
        "        double gpa = store.calcGPA(null).getGpa();\n"
        "        if (gpa == 4.0) {\n"
        "            System.out.println(\"PASS: 重修取最高绩点A(4.0)\");\n"
        "        } else {\n"
        "            System.out.println(\"FAIL: 重修应取最高绩点A(4.0)，GPA应为4.0，实际\" + gpa);\n"
        "        }\n"
        "    }\n"
        "}\n"
    )
    src_dir = Path(tempfile.mkdtemp(prefix="gpa_retake_"))
    verifier_path = src_dir / "com" / "interview" / "gpa" / "RetakeVerifier.java"
    verifier_path.parent.mkdir(parents=True, exist_ok=True)
    verifier_path.write_text(verifier_code, encoding="utf-8")
    # 在临时目录中用 javac/java 编译运行，依赖候选项目已编译的 target/classes，
    # 不向候选/题库源码树写入任何文件
    classpath = str(JAVA_DIR / "target" / "classes")
    try:
        compile_result = subprocess.run(
            [_java_cmd("javac"), "-encoding", "UTF-8", "-cp", classpath, str(verifier_path)],
            capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60,
        )
        if compile_result.returncode != 0:
            raise AssertionError(f"编译失败: {(compile_result.stderr or '')[-200:]}")
        result = subprocess.run(
            [_java_cmd("java"), "-cp", os.pathsep.join([str(src_dir), classpath]),
             "com.interview.gpa.RetakeVerifier"],
            capture_output=True, text=True, timeout=30,
            encoding="utf-8", errors="replace",
        )
        output = (result.stdout or "") + (result.stderr or "")
        assert "PASS" in output, f"重修取最高成绩验证失败: {output[-400:]}"
        print("PASS: 用例 3 — 重修取最高绩点而非grade字母序")
    finally:
        shutil.rmtree(src_dir, ignore_errors=True)


# TODO: 候选人请在此扩展更多测试用例（目标 >= 8 个）


def run():
    print("Running acceptance tests for gpa-calculator (Java)\n")
    passed = 0
    total = 0
    for name, fn in [
        ("calc gpa", test_calc_gpa),
        ("detail", test_detail),
        ("retake best grade", test_retake_best_grade),
    ]:
        total += 1
        try:
            fn()
            passed += 1
        except AssertionError as e:
            print(f"FAIL: {name} — {e}")
        except Exception as e:
            print(f"FAIL: {name} — unexpected error: {e}")
    print(f"\n通过: {passed}/{total}")
    if passed < total:
        sys.exit(1)


if __name__ == "__main__":
    run()
