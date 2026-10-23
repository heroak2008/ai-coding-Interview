"""gpa-calculator tests (Java)

通过 mvn exec:java --script 模式在同一 JVM 内顺序执行命令。
"""

import os
import re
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
    # Exercise application output, not Maven logs. Use the same seeded courses
    # as Python/Node.js and invoke the command with an injected real store.
    source = '''
import com.interview.gpa.storage.GPAStore;
import com.interview.gpa.commands.GpaCommands;
import java.util.Map;
public class CommandProbe {
  public static void main(String[] args) {
    GPAStore s = new GPAStore();
    s.addCourse("高数",4,"A",false,"2024-Fall");
    s.addCourse("英语",3,"B",false,"2024-Fall");
    s.addCourse("体育",1,"C",true,"2024-Fall");
    s.addCourse("数据结构",4,"B",false,"2025-Spring");
    s.addCourse("线代",3,"A",false,"2025-Spring");
    s.addCourse("政治",2,"C",true,"2025-Spring");
    GpaCommands.setStore(s);
    if(args[0].equals("calc")) GpaCommands.cmdCalc(Map.of());
    else GpaCommands.cmdDetail(Map.of());
  }
}'''
    with tempfile.TemporaryDirectory(prefix="gpa-command-") as temp:
        probe = Path(temp) / 'CommandProbe.java'
        probe.write_text(source, encoding='utf-8')
        classpath = str(JAVA_DIR / 'target/classes')
        compiled = subprocess.run([_java_cmd('javac'), '-encoding', 'UTF-8', '-cp', classpath, str(probe)],
                                  capture_output=True, encoding='utf-8', errors='replace', timeout=60)
        assert compiled.returncode == 0, compiled.stderr
        return subprocess.run([_java_cmd('java'), '-Dfile.encoding=UTF-8', '-cp', os.pathsep.join([temp, classpath]), 'CommandProbe', commands[0]],
                              capture_output=True, encoding='utf-8', errors='replace', timeout=10)


def test_calc_gpa():
    result = run_script(['calc'])
    assert result.returncode == 0, f"calc 应返回 0，实际 {result.returncode}"
    assert re.search(r'(?<![\d.])3\.50?(?!\d)', result.stdout), f"应输出 GPA 3.50，实际: {result.stdout!r}"
    print("PASS: 用例 1 — calc 计算 GPA 正常工作")


def test_detail():
    result = run_script(['detail'])
    assert result.returncode == 0, f"detail 应返回 0，实际 {result.returncode}"
    for course in ("高数", "英语", "数据结构", "线代"):
        assert course in result.stdout, f"detail 缺少课程 {course}"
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
        assert result.returncode == 0 and "PASS" in output, f"重修取最高成绩验证失败: {output[-400:]}"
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
