"""Calculate the common 42 + 58 score, without making a hiring decision.

python score_interview.py --template
python score_interview.py --auto-score 34 --manual interview.json
Each item in the manual JSON has rating (null, 0, 0.5, 1) and evidence.
"""

import argparse
import json
import math
from pathlib import Path

RUBRIC = json.loads(Path(__file__).with_name("manual_rubric.json").read_text(encoding="utf-8"))


def blank_form():
    return {item["id"]: {"rating": None, "evidence": ""} for item in RUBRIC["items"]}


def calculate(auto_score, manual):
    if (type(auto_score) not in (int, float) or not math.isfinite(auto_score)
            or not 0 <= auto_score <= 42):
        raise ValueError("自动评分必须是 0–42 的有限数值；使用脚本的 /42 建议分，不使用原始分")
    expected = {item["id"] for item in RUBRIC["items"]}
    if not isinstance(manual, dict) or set(manual) - expected:
        raise ValueError("人工表必须是对象，且不得含未知项目")
    pending, dimensions = [], {}
    for item in RUBRIC["items"]:
        entry = manual.get(item["id"], {"rating": None, "evidence": ""})
        if not isinstance(entry, dict) or set(entry) - {"rating", "evidence"}:
            raise ValueError(item["id"] + " 的格式错误")
        rating = entry.get("rating")
        if rating is None:
            pending.append(item["id"])
            continue
        if type(rating) not in (int, float) or rating not in (0, 0.5, 1):
            raise ValueError(item["id"] + " 的 rating 只能是 null、0、0.5 或 1")
        evidence = entry.get("evidence")
        if not isinstance(evidence, str) or not evidence.strip():
            raise ValueError(item["id"] + " 已打分但缺少观察证据")
        dimension = item["dimension"]
        dimensions[dimension] = dimensions.get(dimension, 0) + item["weight"] * rating
    subtotal = sum(dimensions.values())
    return {
        "rubric_version": RUBRIC["version"],
        "automatic": auto_score,
        "manual_observed_subtotal": subtotal,
        "manual": None if pending else subtotal,
        "total": None if pending else round(auto_score + subtotal, 2),
        "dimensions": dimensions,
        "pending": pending,
        "note": "未观察项不计作零分。完整总分仍须结合级别额外要求，由面试官作结论。",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", action="store_true", help="输出未填写的 JSON 评分表")
    parser.add_argument("--auto-score", type=float)
    parser.add_argument("--manual", type=Path)
    args = parser.parse_args(argv)
    if args.template:
        result = blank_form()
    else:
        if args.auto_score is None or args.manual is None:
            parser.error("需要 --auto-score 和 --manual，或单独使用 --template")
        try:
            result = calculate(args.auto_score, json.loads(args.manual.read_text(encoding="utf-8-sig")))
        except (OSError, ValueError) as error:
            parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
