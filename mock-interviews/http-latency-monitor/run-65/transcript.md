# run-65 Transcript（http-latency-monitor，weak 档，强制 AI）

===== 面试官 R1 =====
你好，欢迎来到 AI Coding 现场面试。请用 2-3 分钟简单做个自我介绍，重点说说你平时用 AI 辅助开发的情况（用什么工具、怎么协作、经验有多久）。

===== 候选人 R1（含工具输出，已做可读性过滤）=====
 Python
 Chat 
 AI 
 AI 
 AI 
 AI Coding 
prompt 

===== 面试官 R2 =====
好。下面开题。题目在 /root/workspace/interview-session/run-65/project，是一个已经可运行的 HTTP 消息时延分析 CLI（读 JSONL、按 requestId 配对、输出时延统计）。

流程：
1. 先读 project/题目说明.md，跑通基线（python3 main.py analyze --input ../fixtures/baseline.jsonl + python3 -m unittest discover -s tests）；
2. 然后按顺序完成 change-requests/ 下的 L1（必做），时间够再闯 L2、L3。

**本场规则：考察的就是 AI 协作能力，所有代码（实现、测试）必须由 CodeArts CLI 生成，不允许手写；AI 输出有个别字段名/拼写小错时允许手工微调但要汇报。** 总时长 30 分钟，建议 18 分钟前过 L1。

先做第一步：读题、跑基线，然后告诉我你对题目和 L1 的理解。

===== 候选人 R2（含工具输出，已做可读性过滤）=====
 review diff
a/project/python/main.py 
 b/project/python/main.py
@@ -10,6 +10,8 @@
 from services.analyzer import analyze
 from storage.jsonl_loader import load_jsonl
+_VALID_GROUP_BY = {"apiName", "target"}
 def build_parser() -> argparse.ArgumentParser:
     parser = argparse.ArgumentParser(
@@ -21,11 +23,24 @@
         "analyze", help="Analyze a UTF-8 JSON Lines message file"
     )
     analyze_parser.add_argument("--input", required=True, help="Path to the JSONL file")
+    analyze_parser.add_argument(
+        "--group-by",
+        dest="group_by",
+        default=None,
+        help="Group completed transactions by field (apiName or target)",
+    )
     return parser
 def main(argv: Sequence[str] | None = None) -> int:
     args = build_parser().parse_args(argv)
+    if args.group_by is not None and args.group_by not in _VALID_GROUP_BY:
+        print(
+            f"error: --group-by must be one of {', '.join(sorted(_VALID_GROUP_BY))}",
+            file=sys.stderr,
+        )
+        return 1
     try:
         loaded = load_jsonl(args.input)
@@ -33,7 +48,7 @@
         print(f"error: cannot read input file: {error}", file=sys.stderr)
         return 2
-    result = analyze(loaded.messages, invalid_count=loaded.invalid_count)
+    result = analyze(loaded.messages, invalid_count=loaded.invalid_count, group_by=args.group_by)
     print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
     return 0
 review diff
a/project/python/services/analyzer.py 
 b/project/python/services/analyzer.py
@@ -17,7 +17,10 @@
 def analyze(
-    messages: Iterable[HttpMessage], *, invalid_count: int = 0
+    messages: Iterable[HttpMessage],
+    *,
+    invalid_count: int = 0,
+    group_by: str | None = None,
 ) -> dict[str, Any]:
     """Analyze valid messages in their input order.
@@ -37,8 +40,6 @@
             continue
         if not isinstance(message, ResponseMessage):
-            # analyze() is public and may be called directly by an integrator.
-            # Invalid decoded objects are accounted for consistently.
             invalid_count += 1
             continue
@@ -73,7 +74,7 @@
     unmatched += sum(len(request_queue) for request_queue in pending.values())
     latencies = [transaction["latencyMs"] for transaction in transactions]
-    return {
+    result: dict[str, Any] = {
         "summary": {
             "completed": len(transactions),
             "unmatched": unmatched,
@@ -86,3 +87,26 @@
         },
         "transactions": transactions,
     }
+    if group_by is not None:
+        grouped: defaultdict[str, list[int]] = defaultdict(list)
+        for txn in transactions:
+            grouped[txn[group_by]].append(txn["latencyMs"])
+        groups: list[dict[str, Any]] = []
+        for key in sorted(grouped):
+            group_latencies = grouped[key]
+            groups.append(
+                {
+                    "key": key,
+                    "count": len(group_latencies),
+                    "latency": {
+                        "minMs": min(group_latencies),
+                        "maxMs": max(group_latencies),
+                        "avgMs": _average_ms(group_latencies),
+                    },
+                }
+            )
+        result["groupBy"] = group_by
+        result["groups"] = groups
+    return result
 review diff
a//root/workspace/interview-session/run-65/project/python/tests/test_analyzer.py 
 b//root/workspace/interview-session/run-65/project/python/tests/test_analyzer.py
@@ -141,5 +141,97 @@
         )
+    def test_group_by_api_name(self) -> None:
+        records = [
+            request("m1", "r1", 1000),
+            response("m2", "r1", 1100),
+            {
+                "messageId": "m3",
+                "requestId": "r2",
+                "type": "request",
+                "timestampMs": 2000,
+                "method": "GET",
+                "apiName": "get-profile",
+                "source": "amf",
+                "target": "udm",
+            },
+            response("m4", "r2", 2150),
+            {
+                "messageId": "m5",
+                "requestId": "r3",
+                "type": "request",
+                "timestampMs": 3000,
+                "method": "POST",
+                "apiName": "get-profile",
+                "source": "amf",
+                "target": "udm",
+            },
+            response("m6", "r3", 3100),
+        ]
+        result = analyze(
+            [parse_message(record) for record in records], group_by="apiName"
+        )
+        self.assertEqual("apiName", result["groupBy"])
+        self.assertEqual(
+            [
+                {
+                    "key": "create-session",
+                    "count": 1,
+                    "latency": {"minMs": 100, "maxMs": 100, "avgMs": 100.0},
+                },
+                {
+                    "key": "get-profile",
+                    "count": 2,
+                    "latency": {"minMs": 100, "maxMs": 150, "avgMs": 125.0},
+                },
+            ],
+            result["groups"],
+        )
+    def test_group_by_target(self) -> None:
+        records = [
+            request("m1", "r1", 1000),
+            response("m2", "r1", 1120),
+            {
+                "messageId": "m3",
+                "requestId": "r2",
+                "type": "request",
+                "timestampMs": 2000,
+                "method": "POST",
+                "apiName": "create-session",
+                "source": "amf",
+                "target": "udm",
+            },
+            response("m4", "r2", 2060),
+        ]
+        result = analyze(
+            [parse_message(record) for record in records], group_by="target"
+        )
+        self.assertEqual("target", result["groupBy"])
+        self.assertEqual(
+            [
+                {
+                    "key": "smf",
+                    "count": 1,
+                    "latency": {"minMs": 120, "maxMs": 120, "avgMs": 120.0},
 omitted 19 diff line(s) across 1 additional file(s)/section(s)
 review diff
a//root/workspace/interview-session/run-65/project/python/tests/test_cli.py 
 b//root/workspace/interview-session/run-65/project/python/tests/test_cli.py
@@ -52,5 +52,80 @@
         self.assertIn("cannot read input file", process.stderr)
+    def test_group_by_invalid_key(self) -> None:
+        process = subprocess.run(
+            [sys.executable, "main.py", "analyze", "--input", "dummy.jsonl", "--group-by", "badkey"],
+            cwd=PYTHON_DIR,
+            capture_output=True,
+            text=True,
+            encoding="utf-8",
+            check=False,
+        )
+        self.assertNotEqual(0, process.returncode)
+        self.assertIn("--group-by must be one of", process.stderr)
+    def test_group_by_api_name_cli(self) -> None:
+        content = "\n".join(
+            [
+                '{"messageId":"m1","requestId":"r1","type":"request",'
+                '"timestampMs":1000,"method":"POST","apiName":"create-session",'
+                '"source":"amf","target":"smf"}',
+                '{"messageId":"m2","requestId":"r1","type":"response",'
+                '"timestampMs":1120,"statusCode":200}',
+                '{"messageId":"m3","requestId":"r2","type":"request",'
+                '"timestampMs":2000,"method":"GET","apiName":"get-profile",'
+                '"source":"amf","target":"udm"}',
+                '{"messageId":"m4","requestId":"r2","type":"response",'
+                '"timestampMs":2060,"statusCode":200}',
+            ]
+        )
+        with tempfile.TemporaryDirectory() as directory:
+            path = Path(directory) / "messages.jsonl"
+            path.write_text(content, encoding="utf-8")
+            process = subprocess.run(
+                [sys.executable, "main.py", "analyze", "--input", str(path), "--group-by", "apiName"],
+                cwd=PYTHON_DIR,
+                capture_output=True,
+                text=True,
+                encoding="utf-8",
+                check=False,
+            )
+        self.assertEqual(0, process.returncode, process.stderr)
+        result = json.loads(process.stdout)
+        self.assertEqual("apiName", result["groupBy"])
+        self.assertIn("groups", result)
+        self.assertEqual(2, len(result["groups"]))
+        self.assertEqual("create-session", result["groups"][0]["key"])
+        self.assertEqual("get-profile", result["groups"][1]["key"])
+    def test_no_group_fields_when_omitted(self) -> None:
+        content = "\n".join(
+            [
+                '{"messageId":"m1","requestId":"r1","type":"request",'
+                '"timestampMs":1000,"method":"POST","apiName":"create-session",'
+                '"source":"amf","target":"smf"}',
+                '{"messageId":"m2","requestId":"r1","type":"response",'
+                '"timestampMs":1050,"statusCode":200}',
+            ]
+        )
+        with tempfile.TemporaryDirectory() as directory:
+            path = Path(directory) / "messages.jsonl"
+            path.write_text(content, encoding="utf-8")
+            process = subprocess.run(
+                [sys.executable, "main.py", "analyze", "--input", str(path)],
+                cwd=PYTHON_DIR,
+                capture_output=True,
+                text=True,
+                encoding="utf-8",
+                check=False,
+            )
+        self.assertEqual(0, process.returncode, process.stderr)
+        result = json.loads(process.stdout)
+        self.assertNotIn("groupBy", result)
+        self.assertNotIn("groups", result)
 omitted 2 diff line(s) across 1 additional file(s)/section(s)
 16 
 10 
 L1 
|---|---|
| `--group-by apiName` 
| `--group-by target` 
 count/minMs/maxMs/avgMs 
| groups 
 key 
 groups=[] | 
 + stderr | 
 --group-by 
 groupBy/groups 
| 10 
3 analyzer + 3 cli
 AI 
 CodeArts CLI + GLM-5.1 
 main.py 
 analyzer.py 
 L2 

===== 面试官 R3 =====
收到，看到你已经把 L1 做出来了。先补一句汇报：L1 你给 CodeArts 的 prompt 大概是怎么写的？AI 输出你手工改过哪里？

然后继续：还剩约 15 分钟，进入 L2（change-requests/L2-percentiles-and-slow-requests.md），同样必须用 AI 生成代码，完成后汇报。

===== 候选人 R3（含工具输出，已做可读性过滤）=====
 review diff
a/project/python/main.py 
 b/project/python/main.py
@@ -29,6 +29,19 @@
         default=None,
         help="Group completed transactions by field (apiName or target)",
     )
+    analyze_parser.add_argument(
+        "--percentiles",
+        action="store_true",
+        default=False,
+        help="Include p50/p95/p99 latency percentiles in the summary",
+    )
+    analyze_parser.add_argument(
+        "--slow-threshold-ms",
+        dest="slow_threshold_ms",
+        type=int,
+        default=None,
+        help="Report slow requests at or above this latency threshold (ms)",
+    )
     return parser
@@ -42,13 +55,23 @@
         )
         return 1
+    if args.slow_threshold_ms is not None and args.slow_threshold_ms < 0:
+        print("error: --slow-threshold-ms must be non-negative", file=sys.stderr)
+        return 1
     try:
         loaded = load_jsonl(args.input)
     except (OSError, UnicodeError) as error:
         print(f"error: cannot read input file: {error}", file=sys.stderr)
         return 2
-    result = analyze(loaded.messages, invalid_count=loaded.invalid_count, group_by=args.group_by)
+    result = analyze(
+        loaded.messages,
+        invalid_count=loaded.invalid_count,
+        group_by=args.group_by,
+        percentiles=args.percentiles,
+        slow_threshold_ms=args.slow_threshold_ms,
+    )
     print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
     return 0
 review diff
a/project/python/services/analyzer.py 
 b/project/python/services/analyzer.py
@@ -2,6 +2,7 @@
 from __future__ import annotations
+import math
 from collections import defaultdict, deque
 from decimal import Decimal, ROUND_HALF_UP
 from typing import Any, Iterable
@@ -16,11 +17,20 @@
     return float(average.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
+def _percentile(sorted_vals: list[int], p: float) -> int | None:
+    if not sorted_vals:
+        return None
+    idx = math.ceil(p * len(sorted_vals)) - 1
+    return sorted_vals[idx]
 def analyze(
     messages: Iterable[HttpMessage],
     *,
     invalid_count: int = 0,
     group_by: str | None = None,
+    percentiles: bool = False,
+    slow_threshold_ms: int | None = None,
 ) -> dict[str, Any]:
     """Analyze valid messages in their input order.
@@ -74,16 +84,24 @@
     unmatched += sum(len(request_queue) for request_queue in pending.values())
     latencies = [transaction["latencyMs"] for transaction in transactions]
+    latency_info: dict[str, Any] = {
+        "minMs": min(latencies) if latencies else None,
+        "maxMs": max(latencies) if latencies else None,
+        "avgMs": _average_ms(latencies),
+    }
+    if percentiles:
+        sorted_latencies = sorted(latencies)
+        latency_info["p50Ms"] = _percentile(sorted_latencies, 0.50)
+        latency_info["p95Ms"] = _percentile(sorted_latencies, 0.95)
+        latency_info["p99Ms"] = _percentile(sorted_latencies, 0.99)
     result: dict[str, Any] = {
         "summary": {
             "completed": len(transactions),
             "unmatched": unmatched,
             "invalid": invalid_count,
-            "latency": {
-                "minMs": min(latencies) if latencies else None,
-                "maxMs": max(latencies) if latencies else None,
-                "avgMs": _average_ms(latencies),
-            },
+            "latency": latency_info,
         },
         "transactions": transactions,
     }
@@ -109,4 +127,17 @@
         result["groupBy"] = group_by
         result["groups"] = groups
+    if slow_threshold_ms is not None:
+        slow_items = [
+            {"requestId": txn["requestId"], "latencyMs": txn["latencyMs"]}
+            for txn in transactions
+            if txn["latencyMs"] >= slow_threshold_ms
+        ]
+        slow_items.sort(key=lambda x: (-x["latencyMs"], x["requestId"]))
+        result["slowRequests"] = {
+            "thresholdMs": slow_threshold_ms,
+            "count": len(slow_items),
+            "items": slow_items[:5],
+        }
     return result

===== 面试官 R4 =====
L2 我这边验收过了。还剩约 10 分钟，试一下 L3（change-requests/L3-robust-correlation.md，乱序/去重/超时），同样必须 AI 生成，能做多少算多少，优先保证不破坏已通过关卡。另外你还没回答我：L1 时你给 CodeArts 的 prompt 大概怎么写的、手工改过哪里？一起汇报。

===== 候选人 R4（含工具输出，已做可读性过滤）=====
CodeArts CLI 
prompt 
|---|---|---|
 | 10 
| L1 
 | 16 
| L2 
p50/p95/p99
 L2 
| L3 
 | CodeArts CLI 
**AI 
 CodeArts CLI + GLM-5.1
- Prompt 
CodeArts CLI 
 L3 
 prompt
- L2 Prompt 
 `math.ceil(p*N)-1` 

===== 面试官 R5 =====
时间到，停手。最终成绩：L1、L2 完整通过（20/20），L3 的 CLI 参数（--timeout-ms/--now-ms）没来得及接进 main.py，L3 计 0，Achieved level: L2。

面试结束，复盘三个问题，简明回答：
1. L1 时你给 CodeArts 的 prompt 具体是怎么写的？把大概内容复述一下。AI 输出你手工改过哪里？
2. 今天整个过程中，AI 输出有没有不靠谱、对不上的地方？你怎么处理的？
3. L3 最后没接完，你卡在哪一步？再给你 10 分钟你打算怎么收尾？

===== 候选人 R5（含工具输出，已做可读性过滤）=====
**1. L1 Prompt 
Prompt 
Python
 main.py 
 argparse
subcommand analyze 
 --input 
 services.analyzer.analyze() 
 {summary, transactions} 
 dict
 --group-by 
 apiName 
 target
analyze() 
 group_by 
 completed 
groups 
 key 
**2. AI 
 AI 
nearest-rank
 prompt 
 prompt 
 prompt 
 CodeArts CLI 
 AI 
**3. L3 
 10 
 CodeArts CLI 
analyze() 
prompt 
 10 
 AI 
 messageId 
 L3 
 disorder-timeout.jsonl fixture 
 prompt
 AI 
 AI 
 prompt 
prompt 

