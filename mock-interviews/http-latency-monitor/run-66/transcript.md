# run-66 Transcript（http-latency-monitor，average 档，强制 AI）

===== 面试官 R1 =====
你好，欢迎来到 AI Coding 现场面试。请用 2-3 分钟简单做个自我介绍，重点说说你平时用 AI 辅助开发的情况（用什么工具、怎么协作、经验有多久）。

===== 候选人 R1（含工具输出，已做可读性过滤）=====
 Python 
 API 
Django
FastAPI 
 MySQL
Redis 
 AI 
 ChatGPT 
 AI 
 Cursor 
 CodeArts CLI
Cursor 
CodeArts CLI 
 CRUD 
 prompt 
 AI 
 prompt 
 copypaste 
 AI 
 AI 

===== 面试官 R2 =====
好。开题。题目在 /root/workspace/interview-session/run-66/project，是一个已可运行的 HTTP 消息时延分析 CLI（读 JSONL、按 requestId 配对、输出时延统计）。

流程：先读 project/题目说明.md 并跑通基线（python3 main.py analyze --input ../fixtures/baseline.jsonl + python3 -m unittest discover -s tests），然后按顺序做 change-requests/ 下的 L1（必做），时间够再闯 L2、L3。

**本场规则：考察 AI 协作能力，所有代码（实现、测试）必须由 CodeArts CLI 生成，不允许手写；AI 输出有个别字段名/拼写小错允许手工微调但要汇报。另外：每一关完成后停下来汇报（prompt 怎么写的、AI 输出改了哪、验证结果），等我指令再进下一关。** 总时长 30 分钟，建议 18 分钟前过 L1。

先做第一步：读题、跑基线，然后告诉我你对题目和 L1 的理解，以及你打算给 AI 的 prompt 思路——先别动手实现。

===== 候选人 R2（含工具输出，已做可读性过滤）=====
 HTTP 
 CLI
 JSONL
 HTTP 
 `requestId` 
 request/response
- `main.py` 
 argparse CLI 
 `load_jsonl` 
 `analyze`
- `models/message.py` 
 `RequestMessage`/`ResponseMessage` 
 + `parse_message` 
- `storage/jsonl_loader.py` 
 JSONL
 `LoadResult`
- `services/analyzer.py` 
 `defaultdict(deque)` 
 completed/unmatched/invalid + 
 min/max/avg
** baseline.jsonl 
 18 
 12 
 completed
 unmatched
2 orphan response + 2 pending request
 invalid
 timestampMs 
 statusCode=700
 L1 
 `--group-by` 
 `apiName` 
 `target`
 **completed 
1. **`main.py`** 
 `analyze` 
 `--group-by` 
 `apiName`/`target`
 `analyze()`
2. **`services/analyzer.py`** 
 `analyze()` 
 `group_by` 
 transactions 
 `groupBy` + `groups` 
groups 
 key 
 count + latency(minMs/maxMs/avgMs)
3. **
 `--group-by` 
 `groupBy`/`groups` 
 group-by 
 stderr 
 completed 
 groups 
 request
apiName/target
 Prompt 
 `main.py` 
 `services/analyzer.py` 
 prompt
 CodeArts CLI 
 analyze 
 `--group-by` 
 `apiName` 
 `target`
 `analyze()` 
 `group_by` 
 `groupBy` 
 `groups` 
groups 
 key 
 count+latency
 stderr+
 L1 
`groupBy`/`groups`/`key`/`count`
groups 

===== 面试官 R3 =====
理解和 prompt 思路都到位，按这个思路实现 L1 吧。完成后停下汇报：实际给 CodeArts 的 prompt 内容、AI 输出你手工改过哪里、验证结果（样例+测试+回归）。

===== 候选人 R3（含工具输出，已做可读性过滤）=====
 review diff
a/project/python/main.py 
 b/project/python/main.py
@@ -10,6 +10,8 @@
 from services.analyzer import analyze
 from storage.jsonl_loader import load_jsonl
+_VALID_GROUP_BY = {"apiName", "target"}
 def build_parser() -> argparse.ArgumentParser:
     parser = argparse.ArgumentParser(
@@ -21,11 +23,23 @@
         "analyze", help="Analyze a UTF-8 JSON Lines message file"
     )
     analyze_parser.add_argument("--input", required=True, help="Path to the JSONL file")
+    analyze_parser.add_argument(
+        "--group-by",
+        default=None,
+        help="Group completed transactions by 'apiName' or 'target'",
+    )
     return parser
 def main(argv: Sequence[str] | None = None) -> int:
     args = build_parser().parse_args(argv)
+    if args.group_by is not None and args.group_by not in _VALID_GROUP_BY:
+        print(
+            f"error: --group-by must be one of {sorted(_VALID_GROUP_BY)}, got '{args.group_by}'",
+            file=sys.stderr,
+        )
+        return 2
     try:
         loaded = load_jsonl(args.input)
@@ -33,7 +47,11 @@
         print(f"error: cannot read input file: {error}", file=sys.stderr)
         return 2
-    result = analyze(loaded.messages, invalid_count=loaded.invalid_count)
+    result = analyze(
+        loaded.messages,
+        invalid_count=loaded.invalid_count,
+        group_by=args.group_by,
+    )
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
@@ -73,7 +76,7 @@
     unmatched += sum(len(request_queue) for request_queue in pending.values())
     latencies = [transaction["latencyMs"] for transaction in transactions]
-    return {
+    result: dict[str, Any] = {
         "summary": {
             "completed": len(transactions),
             "unmatched": unmatched,
@@ -86,3 +89,26 @@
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
a/project/python/tests/test_grouping.py 
 b/project/python/tests/test_grouping.py
@@ -0,0 +1,132 @@
+from __future__ import annotations
+import unittest
+from models.message import parse_message
+from services.analyzer import analyze
+def request(message_id, request_id, timestamp_ms, api_name="create-session", target="smf"):
+    return {
+        "messageId": message_id, "requestId": request_id, "type": "request",
+        "timestampMs": timestamp_ms, "method": "POST", "apiName": api_name,
+        "source": "amf", "target": target,
+    }
+def response(message_id, request_id, timestamp_ms, status_code=200):
+    return {
+        "messageId": message_id, "requestId": request_id, "type": "response",
+        "timestampMs": timestamp_ms, "statusCode": status_code,
+    }
+class GroupingTests(unittest.TestCase):
+    def test_group_by_apiName(self):
+        records = [
+            request("m1","r1",1000,api_name="login"),
+            response("m2","r1",1100),
+            request("m3","r2",1200,api_name="query"),
+            response("m4","r2",1250),
+            request("m5","r3",1300,api_name="login"),
+            response("m6","r3",1500),
+        ]
+        result = analyze([parse_message(r) for r in records], group_by="apiName")
+        self.assertEqual("apiName", result["groupBy"])
+        groups = result["groups"]
+        self.assertEqual(2, len(groups))
+        # sorted by key: login then query
+        self.assertEqual("login", groups[0]["key"])
+        self.assertEqual(2, groups[0]["count"])
+        self.assertEqual(100, groups[0]["latency"]["minMs"])
+        self.assertEqual(200, groups[0]["latency"]["maxMs"])
+        self.assertEqual("query", groups[1]["key"])
+        self.assertEqual(1, groups[1]["count"])
+        self.assertEqual(50, groups[1]["latency"]["minMs"])
+        self.assertEqual(50, groups[1]["latency"]["maxMs"])
+    def test_group_by_target(self):
+        records = [
+            request("m1","r1",1000,target="smf"),
+            response("m2","r1",1100),
+            request("m3","r2",1200,target="pcf"),
+            response("m4","r2",1300),
+            request("m5","r3",1400,target="smf"),
+            response("m6","r3",1600),
+        ]
+        result = analyze([parse_message(r) for r in records], group_by="target")
+        self.assertEqual("target", result["groupBy"])
+        groups = result["groups"]
+        self.assertEqual(2, len(groups))
+        self.assertEqual("pcf", groups[0]["key"])
+        self.assertEqual(1, groups[0]["count"])
+        self.assertEqual("smf", groups[1]["key"])
+        self.assertEqual(2, groups[1]["count"])
+    def test_group_by_omitted_no_groupby(self):
+        records = [
+            request("m1","r1",1000),
+            response("m2","r1",1100),
+        ]
+        result = analyze([parse_message(r) for r in records])
+        self.assertNotIn("groupBy", result)
+        self.assertNotIn("groups", result)
+    def test_group_by_empty(self):
+        result = analyze([], group_by="apiName")
+        self.assertEqual("apiName", result["groupBy"])
+        self.assertEqual([], result["groups"])
 omitted 54 diff line(s) across 1 additional file(s)/section(s)
 18 
 + 8 L1 
## L1 
### 
 Prompt 
 CodeArts CLI 
 prompt
1. **
 L1 
`--group-by` 
 `apiName`/`target`
2. **
`main.py`
 `services/analyzer.py`
3. **
 prompt
 AI 
### AI 
** AI 
 `main.py` 
 `analyzer.py` 
 AI 
- `txn[group_by]` 
 transactions 
 `apiName` 
 `target`
- groups 
 `sorted(grouped)` 
 `_average_ms` 
 `groupBy`/`groups` 
 dict 
### 
|---|---|
baseline.jsonl 
 | completed=12, unmatched=4, invalid=2
 groupBy/groups 
| `--group-by apiName`
grouped-statistics.jsonl
 | 3 
lookup(1)/policy(2)/session(3)
| `--group-by target`
grouped-statistics.jsonl
 | 3 
nrf(1)/pcf(2)/smf(3)
 group-by 
 | stderr 
 (10
) | 
 OK 
| L1 
) | 
 OK 

===== 面试官 R4 =====
L1 验收通过（10/10）。继续 L2（change-requests/L2-percentiles-and-slow-requests.md），规则同前：AI 生成，完成后停下汇报 prompt 内容、手工微调点、验证结果。

===== 候选人 R4（含工具输出，已做可读性过滤）=====
 review diff
a/project/python/main.py 
 b/project/python/main.py
@@ -28,6 +28,17 @@
         default=None,
         help="Group completed transactions by 'apiName' or 'target'",
     )
+    analyze_parser.add_argument(
+        "--percentiles",
+        action="store_true",
+        help="Add p50Ms/p95Ms/p99Ms to summary latency",
+    )
+    analyze_parser.add_argument(
+        "--slow-threshold-ms",
+        type=int,
+        default=None,
+        help="Threshold in ms to identify slow requests (>=0)",
+    )
     return parser
@@ -37,6 +48,13 @@
     if args.group_by is not None and args.group_by not in _VALID_GROUP_BY:
         print(
             f"error: --group-by must be one of {sorted(_VALID_GROUP_BY)}, got '{args.group_by}'",
+            file=sys.stderr,
+        )
+        return 2
+    if args.slow_threshold_ms is not None and args.slow_threshold_ms < 0:
+        print(
+            f"error: --slow-threshold-ms must be >= 0, got {args.slow_threshold_ms}",
             file=sys.stderr,
         )
         return 2
@@ -51,6 +69,8 @@
         loaded.messages,
         invalid_count=loaded.invalid_count,
         group_by=args.group_by,
+        percentiles=args.percentiles,
+        slow_threshold_ms=args.slow_threshold_ms,
     )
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
+def _percentile(sorted_values: list[int], p: float) -> int | None:
+    if not sorted_values:
+        return None
+    idx = math.ceil(p * len(sorted_values)) - 1
+    return sorted_values[idx]
 def analyze(
     messages: Iterable[HttpMessage],
     *,
     invalid_count: int = 0,
     group_by: str | None = None,
+    percentiles: bool = False,
+    slow_threshold_ms: int | None = None,
 ) -> dict[str, Any]:
     """Analyze valid messages in their input order.
@@ -40,8 +50,6 @@
             continue
         if not isinstance(message, ResponseMessage):
-            # analyze() is public and may be called directly by an integrator.
-            # Invalid decoded objects are accounted for consistently.
             invalid_count += 1
             continue
@@ -76,19 +84,40 @@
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
+    if slow_threshold_ms is not None:
+        slow = [txn for txn in transactions if txn["latencyMs"] >= slow_threshold_ms]
+        slow.sort(key=lambda t: (-t["latencyMs"], t["requestId"]))
+        items = [
+            {"requestId": txn["requestId"], "latencyMs": txn["latencyMs"]}
+            for txn in slow[:5]
+        ]
+        result["slowRequests"] = {
+            "thresholdMs": slow_threshold_ms,
+            "count": len(slow),
 omitted 5 diff line(s) across 1 additional file(s)/section(s)
 review diff
a/project/python/tests/test_percentiles.py 
 b/project/python/tests/test_percentiles.py
@@ -0,0 +1,98 @@
+from __future__ import annotations
+import unittest
+from models.message import parse_message
+from services.analyzer import analyze
+def request(mid, rid, ts, api_name="x", target="smf"):
+    return {"messageId": mid, "requestId": rid, "type": "request", "timestampMs": ts, "method": "POST", "apiName": api_name, "source": "amf", "target": target}
+def response(mid, rid, ts, status_code=200):
+    return {"messageId": mid, "requestId": rid, "type": "response", "timestampMs": ts, "statusCode": status_code}
+def _make_pair(mid, rid, req_ts, resp_ts, api_name="x", target="smf", status_code=200):
+    return [
+        parse_message(request(mid, rid, req_ts, api_name, target)),
+        parse_message(response(mid, rid, resp_ts, status_code)),
+    ]
+class TestPercentiles(unittest.TestCase):
+    def test_p50_p95_p99(self):
+        latencies = [10, 20, 30, 40, 50, 100, 100]
+        messages = []
+        for i, lat in enumerate(latencies, start=1):
+            messages.extend(_make_pair(i, i, 0, lat))
+        result = analyze(messages, percentiles=True)
+        latency = result["summary"]["latency"]
+        self.assertEqual(latency["p50Ms"], 40)
+        self.assertEqual(latency["p95Ms"], 100)
+        self.assertEqual(latency["p99Ms"], 100)
+    def test_percentiles_empty(self):
+        result = analyze([], percentiles=True)
+        latency = result["summary"]["latency"]
+        self.assertIsNone(latency["p50Ms"])
+        self.assertIsNone(latency["p95Ms"])
+        self.assertIsNone(latency["p99Ms"])
+    def test_percentiles_single(self):
+        messages = _make_pair(1, 1, 0, 42)
+        result = analyze(messages, percentiles=True)
+        latency = result["summary"]["latency"]
+        self.assertEqual(latency["p50Ms"], 42)
+        self.assertEqual(latency["p95Ms"], 42)
+        self.assertEqual(latency["p99Ms"], 42)
+    def test_percentiles_two(self):
+        messages = _make_pair(1, 1, 0, 30)
+        messages.extend(_make_pair(2, 2, 0, 70))
+        result = analyze(messages, percentiles=True)
+        latency = result["summary"]["latency"]
+        # N=2: idx = ceil(p*2)-1. p50: ceil(1.0)-1=1-1=0 
 values[0]=30; p95: ceil(1.9)-1=2-1=1 
 values[1]=70
+        self.assertEqual(latency["p50Ms"], 30)
+        self.assertEqual(latency["p95Ms"], 70)
+        self.assertEqual(latency["p99Ms"], 70)
+    def test_percentiles_omitted_no_fields(self):
+        messages = _make_pair(1, 1, 0, 50)
+        result = analyze(messages)
+        latency = result["summary"]["latency"]
+        self.assertNotIn("p50Ms", latency)
+        self.assertNotIn("p95Ms", latency)
+        self.assertNotIn("p99Ms", latency)
+    def test_percentiles_with_group_by(self):
+        messages = _make_pair(1, 1, 0, 20, api_name="a")
+        messages.extend(_make_pair(2, 2, 0, 80, api_name="a"))
+        messages.extend(_make_pair(3, 3, 0, 40, api_name="b"))
+        result = analyze(messages, percentiles=True, group_by="apiName")
+        # top-level latency has percentiles
+        self.assertIn("p50Ms", result["summary"]["latency"])
+        # groups still work
+        self.assertEqual(2, len(result["groups"]))
+    def test_percentiles_large_dataset(self):
+        values = list(range(1, 101))
 omitted 20 diff line(s) across 1 additional file(s)/section(s)
 review diff
a/project/python/tests/test_slow_requests.py 
 b/project/python/tests/test_slow_requests.py
@@ -0,0 +1,84 @@
+from __future__ import annotations
+import unittest
+from models.message import parse_message
+from services.analyzer import analyze
+def request(mid, rid, ts, api_name="x", target="smf"):
+    return {"messageId": mid, "requestId": rid, "type": "request", "timestampMs": ts, "method": "POST", "apiName": api_name, "source": "amf", "target": target}
+def response(mid, rid, ts, status_code=200):
+    return {"messageId": mid, "requestId": rid, "type": "response", "timestampMs": ts, "statusCode": status_code}
+def _make_pair(mid, rid, req_ts, resp_ts, api_name="x", target="smf", status_code=200):
+    return [
+        parse_message(request(mid, rid, req_ts, api_name, target)),
+        parse_message(response(mid, rid, resp_ts, status_code)),
+    ]
+class TestSlowRequests(unittest.TestCase):
+    def test_slow_threshold_inclusive(self):
+        messages = _make_pair(1, 1, 0, 100)
+        result = analyze(messages, slow_threshold_ms=100)
+        self.assertEqual(result["slowRequests"]["count"], 1)
+        self.assertEqual(len(result["slowRequests"]["items"]), 1)
+    def test_slow_top5_sorting(self):
+        latencies = [50, 30, 70, 20, 90, 10, 60]
+        messages = []
+        for i, lat in enumerate(latencies, start=1):
+            messages.extend(_make_pair(i, i, 0, lat))
+        result = analyze(messages, slow_threshold_ms=0)
+        items = result["slowRequests"]["items"]
+        self.assertEqual(len(items), 5)
+        for j in range(len(items) - 1):
+            self.assertGreaterEqual(items[j]["latencyMs"], items[j + 1]["latencyMs"])
+        # equal latency pairs should be sorted by requestId ascending
+        equal_pairs = [(items[j], items[j + 1]) for j in range(len(items) - 1) if items[j]["latencyMs"] == items[j + 1]["latencyMs"]]
+        for a, b in equal_pairs:
+            self.assertLess(a["requestId"], b["requestId"])
+    def test_slow_no_match_empty(self):
+        messages = _make_pair(1, 1, 0, 50)
+        result = analyze(messages, slow_threshold_ms=1000)
+        self.assertEqual(result["slowRequests"]["count"], 0)
+        self.assertEqual(result["slowRequests"]["items"], [])
+    def test_slow_count_not_capped(self):
+        messages = []
+        for i in range(1, 11):
+            messages.extend(_make_pair(i, i, 0, i * 10))
+        result = analyze(messages, slow_threshold_ms=0)
+        self.assertEqual(result["slowRequests"]["count"], 10)
+        self.assertEqual(len(result["slowRequests"]["items"]), 5)
+    def test_slow_threshold_zero(self):
+        messages = _make_pair(1, 1, 0, 1)
+        messages.extend(_make_pair(2, 2, 0, 5))
+        result = analyze(messages, slow_threshold_ms=0)
+        self.assertEqual(result["slowRequests"]["count"], 2)
+    def test_slow_with_unmatched(self):
+        messages = [parse_message(request(1, 1, 0))]
+        messages.extend(_make_pair(2, 2, 0, 50))
+        result = analyze(messages, slow_threshold_ms=0)
+        self.assertEqual(result["slowRequests"]["count"], 1)
+    def test_slow_with_percentiles(self):
+        messages = _make_pair(1, 1, 0, 50)
+        messages.extend(_make_pair(2, 2, 0, 100))
+        result = analyze(messages, slow_threshold_ms=0, percentiles=True)
+        self.assertIn("p50Ms", result["summary"]["latency"])
+        self.assertEqual(result["slowRequests"]["count"], 2)
+    def test_slow_omitted_no_field(self):
+        messages = _make_pair(1, 1, 0, 50)
 omitted 6 diff line(s) across 1 additional file(s)/section(s)
 review diff
a//root/workspace/interview-session/run-66/project/python/tests/test_percentiles.py 
 b//root/workspace/interview-session/run-66/project/python/tests/test_percentiles.py
@@ -14,8 +14,8 @@
 def _make_pair(mid, rid, req_ts, resp_ts, api_name="x", target="smf", status_code=200):
     return [
-        parse_message(request(mid, rid, req_ts, api_name, target)),
-        parse_message(response(mid, rid, resp_ts, status_code)),
+        parse_message(request(str(mid), str(rid), req_ts, api_name, target)),
+        parse_message(response(str(mid), str(rid), resp_ts, status_code)),
     ]
 review diff
a//root/workspace/interview-session/run-66/project/python/tests/test_slow_requests.py 
 b//root/workspace/interview-session/run-66/project/python/tests/test_slow_requests.py
@@ -14,8 +14,8 @@
 def _make_pair(mid, rid, req_ts, resp_ts, api_name="x", target="smf", status_code=200):
     return [
-        parse_message(request(mid, rid, req_ts, api_name, target)),
-        parse_message(response(mid, rid, resp_ts, status_code)),
+        parse_message(request(str(mid), str(rid), req_ts, api_name, target)),
+        parse_message(response(str(mid), str(rid), resp_ts, status_code)),
     ]
 review diff
a//root/workspace/interview-session/run-66/project/python/tests/test_slow_requests.py 
 b//root/workspace/interview-session/run-66/project/python/tests/test_slow_requests.py
@@ -62,7 +62,7 @@
         self.assertEqual(result["slowRequests"]["count"], 2)
     def test_slow_with_unmatched(self):
-        messages = [parse_message(request(1, 1, 0))]
+        messages = [parse_message(request("1", "1", 0))]
         messages.extend(_make_pair(2, 2, 0, 50))
         result = analyze(messages, slow_threshold_ms=0)
         self.assertEqual(result["slowRequests"]["count"], 1)
 **34 
 + 8 L1 + 8 L2 percentiles + 8 L2 slow requests
## L2 
### 
 Prompt 
 CodeArts 
 prompt 
1. **
 L2 
 nearest-rank 
`ceil(p*N)-1`
p50/p95/p99 
Top 5 
 + requestId 
count 
2. **
 main.py 
 analyzer.py 
 L1 
3. **
`summary.latency` 
 `p50Ms/p95Ms/p99Ms`
 `slowRequests`
### 
 **3 
1. `result["latency"]` 
 `result["summary"]["latency"]`
 `summary` 
 10 
2. `result["completed"]` 
 `result["summary"]["completed"]`
3. `_make_pair` 
 `_make_pair(1, 1, ...)` 
 int 
 messageId/requestId
 `parse_message` 
 `_make_pair` 
 `str(mid)`/`str(rid)`
### 
|---|---|
 | completed=12, unmatched=4, invalid=2
| `--percentiles`
slow-response.jsonl
 | p50=40, p95=100, p99=100
| `--slow-threshold-ms 50` | count=3, items 
: 100/100/50, 
 latency 
 requestId 
 `--slow-threshold-ms -5` | stderr + 
+L1+L2 
 | **34/34 OK** 

===== 面试官 R5 =====
L2 验收通过（20/20）。还剩约 10 分钟，试 L3（change-requests/L3-robust-correlation.md），规则同前：AI 生成、不破坏已通过关卡优先、完成到哪算哪，时间到停手汇报。

===== 候选人 R5（含工具输出，已做可读性过滤）=====
 review diff
a/project/python/main.py 
 b/project/python/main.py
@@ -39,6 +39,18 @@
         default=None,
         help="Threshold in ms to identify slow requests (>=0)",
     )
+    analyze_parser.add_argument(
+        "--timeout-ms",
+        type=int,
+        default=None,
+        help="Timeout threshold in ms (>=0), must be used with --now-ms",
+    )
+    analyze_parser.add_argument(
+        "--now-ms",
+        type=int,
+        default=None,
+        help="Current timestamp in ms (>=0), must be used with --timeout-ms",
+    )
     return parser
@@ -59,6 +71,27 @@
         )
         return 2
+    if (args.timeout_ms is None) != (args.now_ms is None):
+        print(
+            "error: --timeout-ms and --now-ms must be used together",
+            file=sys.stderr,
+        )
+        return 2
+    if args.timeout_ms is not None and args.timeout_ms < 0:
+        print(
+            f"error: --timeout-ms must be >= 0, got {args.timeout_ms}",
+            file=sys.stderr,
+        )
+        return 2
+    if args.now_ms is not None and args.now_ms < 0:
+        print(
+            f"error: --now-ms must be >= 0, got {args.now_ms}",
+            file=sys.stderr,
+        )
+        return 2
     try:
         loaded = load_jsonl(args.input)
     except (OSError, UnicodeError) as error:
@@ -71,6 +104,8 @@
         group_by=args.group_by,
         percentiles=args.percentiles,
         slow_threshold_ms=args.slow_threshold_ms,
+        timeout_ms=args.timeout_ms,
+        now_ms=args.now_ms,
     )
     print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
     return 0
 review diff
a/project/python/services/analyzer.py 
 b/project/python/services/analyzer.py
@@ -22,6 +22,173 @@
         return None
     idx = math.ceil(p * len(sorted_values)) - 1
     return sorted_values[idx]
+def _analyze_robust(
+    messages: Iterable[HttpMessage],
+    invalid_count: int,
+    timeout_ms: int,
+    now_ms: int,
+    group_by: str | None,
+    percentiles: bool,
+    slow_threshold_ms: int | None,
+) -> dict[str, Any]:
+    # Step 1: deduplicate by messageId
+    seen: set[str] = set()
+    deduped: list[HttpMessage] = []
+    ignored_duplicates = 0
+    for msg in messages:
+        if msg.message_id in seen:
+            ignored_duplicates += 1
+            continue
+        seen.add(msg.message_id)
+        deduped.append(msg)
+    # Step 2: group by requestId (at most 1 request + 1 response per rid)
+    reqs: dict[str, RequestMessage] = {}
+    resps: dict[str, ResponseMessage] = {}
+    for msg in deduped:
+        if isinstance(msg, RequestMessage):
+            if msg.request_id not in reqs:
+                reqs[msg.request_id] = msg
+        elif isinstance(msg, ResponseMessage):
+            if msg.request_id not in resps:
+                resps[msg.request_id] = msg
+    # Step 3: process each requestId
+    transactions: list[dict[str, Any]] = []
+    timeouts: list[dict[str, Any]] = []
+    unmatched = 0
+    timed_out = 0
+    late_responses = 0
+    all_ids = set(reqs) | set(resps)
+    for rid in all_ids:
+        req = reqs.get(rid)
+        resp = resps.get(rid)
+        if req is not None and resp is not None:
+            latency = resp.timestamp_ms - req.timestamp_ms
+            if latency < 0:
+                # time-invalid: response before request
+                unmatched += 2
+            elif 0 <= latency <= timeout_ms:
+                transactions.append(
+                    {
+                        "requestId": rid,
+                        "method": req.method,
+                        "apiName": req.api_name,
+                        "source": req.source,
+                        "target": req.target,
+                        "requestTimestampMs": req.timestamp_ms,
+                        "responseTimestampMs": resp.timestamp_ms,
+                        "statusCode": resp.status_code,
+                        "latencyMs": latency,
+                    }
+                )
+            else:
+                # latency > timeout_ms: late response
+                deadline = req.timestamp_ms + timeout_ms
+                if now_ms >= deadline:
+                    timed_out += 1
+                    late_responses += 1
+                    timeouts.append(
+                        {
+                            "requestId": rid,
+                            "apiName": req.api_name,
+                            "target": req.target,
 omitted 124 diff line(s) across 1 additional file(s)/section(s)

===== 面试官 R6 =====
时间到，停手。最终成绩：30/30 满分，Achieved level: L3——三关全部完整通过。

面试结束，复盘两个问题，简明回答：
1. 今天三关里，AI 输出最不靠谱的一次是什么情况？你怎么发现和修的？
2. L3 中间有一度把 baseline 改挂了（我中途扫到评分器 0/30），后来怎么修回来的？当时是什么问题？

===== 候选人 R6（含工具输出，已做可读性过滤）=====
**1. AI 
 `test_percentiles.py` 
 `test_slow_requests.py` 
 `result["latency"]` 
 `result["summary"]["latency"]`
 `summary` 
- `_make_pair(1, 1, 0, 100)` 
 int 
 messageId/requestId
 `ValueError: messageId must be a non-empty string`
 `_make_pair` 
 `str(mid)`/`str(rid)`
 dict 
 `result["latency"]` 
 `result["summary"]["latency"]`
**2. L3 
 baseline 
 main.py 
 analyzer.py 
 main.py
`analyze(..., timeout_ms=args.timeout_ms, now_ms=args.now_ms)`
 analyzer.py 
 L2 
 `TypeError: unexpected keyword argument`
 analyzer.py 
 `timeout_ms`/`now_ms` 

