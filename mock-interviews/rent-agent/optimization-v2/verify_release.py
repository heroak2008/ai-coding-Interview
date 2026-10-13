"""Reproduce the scaffold/grading optimization audit without changing run-49.

Run from any directory: python -X utf8 -B verify_release.py
Creates a disposable candidate under the repository, saves command evidence,
and removes only that disposable candidate in finally.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RENT = REPO / "rent-agent"
REFERENCE = HERE.parent / "run-49" / "candidate"
FROZEN = {
    "agent/parser.py": "a59f235f290c75f42f16d67cd40d6c4ecf8a070cc5f16bbd4c36d0edee3cc070",
    "tests/test_model_contract.py": "2f7a3622263ac0dab3b7c1a246180901625ffd9b170bc12f915bf1e7219f47f8",
}


def hashes():
    return {name: hashlib.sha256((REFERENCE / name).read_bytes()).hexdigest() for name in FROZEN}


def main():
    candidate = (REPO / (".qa-rent-" + uuid.uuid4().hex)).resolve()
    if candidate.exists() or candidate.parent != REPO:
        raise RuntimeError("refusing non-new or out-of-repository QA output")
    audit = {"started_utc": datetime.now(timezone.utc).isoformat(), "commands": [],
             "reference_hashes_before": hashes(), "candidate": str(candidate)}

    def run(args, expected=0, contains=()):
        command = [sys.executable, "-X", "utf8", "-B"] + [str(arg) for arg in args]
        process = subprocess.run(command, cwd=REPO, capture_output=True, text=True,
                                 encoding="utf-8", errors="replace", timeout=60)
        audit["commands"].append({"command": command, "exit_code": process.returncode,
                                  "stdout": process.stdout, "stderr": process.stderr})
        output = process.stdout + process.stderr
        if process.returncode != expected or any(text not in output for text in contains):
            raise AssertionError("unexpected result: %s\n%s" % (command, output))
        print("PASS " + " ".join(str(arg) for arg in args), flush=True)

    try:
        if audit["reference_hashes_before"] != FROZEN:
            raise AssertionError("run-49 reference changed; audit fixture must be reviewed")
        run(["-m", "unittest", "discover", "-s", RENT / "auto-judgement" / "tests", "-v"],
            contains=("Ran 33 tests", "OK"))
        run(["-m", "unittest", "discover", "-s", REPO / "auto-judgement" / "tests", "-v"],
            contains=("Ran 7 tests", "OK"))
        run([RENT / "scripts" / "prepare_candidate.py", "--output", candidate])
        audit["package_files"] = sorted(str(path.relative_to(candidate))
                                        for path in candidate.rglob("*") if path.is_file())
        for forbidden in ("auto-judgement", "面试官专用.md", "面试官指南.md", "AI_USAGE.md"):
            if (candidate / forbidden).exists():
                raise AssertionError("interviewer content leaked into candidate package")
        if (candidate / "agent" / "parser.py").read_bytes() != (RENT / "agent" / "parser.py").read_bytes():
            raise AssertionError("starter parser was replaced while packaging")
        if os.name == "nt":
            acl_command = [shutil.which("pwsh") or "powershell.exe", "-NoProfile", "-Command",
                           "Get-Acl -LiteralPath '%s','%s' | Select-Object Path,AreAccessRulesProtected | ConvertTo-Json"
                           % (str(candidate).replace("'", "''"),
                              str(candidate / "agent" / "parser.py").replace("'", "''"))]
            acl = subprocess.run(acl_command, capture_output=True, text=True, timeout=15)
            if acl.returncode:
                raise AssertionError(acl.stderr)
            audit["windows_acl"] = json.loads(acl.stdout)
            if any(entry["AreAccessRulesProtected"] for entry in audit["windows_acl"]):
                raise AssertionError("candidate output still has a protected ACL")
        probe = candidate / "write-probe.txt"
        probe.write_text("editable", encoding="utf-8")
        if probe.read_text(encoding="utf-8") != "editable":
            raise AssertionError("candidate package not editable")
        probe.unlink()
        run([candidate / "scripts" / "verify_level.py", "--level", "task"], expected=1,
            contains=("schema 非法后应只重试一次",))
        run([RENT / "scripts" / "score_candidate.py", "--candidate-root", candidate],
            contains=("自动评分建议: 9/42 分", "interviewer-held regression (5/5)"))
        for name in FROZEN:
            shutil.copy2(REFERENCE / name, candidate / name)
        run([candidate / "scripts" / "verify_level.py", "--level", "task"],
            contains=("task 公开验证通过",))
        run([RENT / "scripts" / "score_candidate.py", "--candidate-root", candidate],
            contains=("自动评分建议: 42/42 分", "candidate-visible tests (23/23)",
                      "interviewer-held regression (5/5)"))
        run([candidate / "scripts" / "run_mock_conversation.py"],
            contains=("链家锁定房源 HF_101（清河家园，7500元/月", "LLM 调用：3 次", "最终动作：rent HF_101"))
        audit["reference_hashes_after"] = hashes()
        if audit["reference_hashes_after"] != FROZEN:
            raise AssertionError("frozen run-49 reference changed during verification")
        audit["result"] = "PASS"
    except Exception as error:
        audit["result"] = "FAIL"
        audit["error"] = str(error)
        raise
    finally:
        # Only the unique QA output created for this audit, never a user package.
        if candidate.parent == REPO and candidate.name.startswith(".qa-rent-") and candidate.exists():
            shutil.rmtree(candidate)
        audit["temporary_candidate_removed"] = not candidate.exists()
        audit["finished_utc"] = datetime.now(timezone.utc).isoformat()
        output = HERE / "evidence" / "verification.json"
        output.parent.mkdir(exist_ok=True)
        output.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("Evidence: " + str(output), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
