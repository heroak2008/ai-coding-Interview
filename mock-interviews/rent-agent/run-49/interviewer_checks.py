"""Unscored interviewer acceptance probes. Never edits the candidate submission.

Exit 0: no findings; 1: findings reproduced; 2: audit execution error.
"""

import importlib.util
import json
import socket
import sys
import threading
import unittest
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse


RUN = Path(__file__).resolve().parent
CANDIDATE = RUN / "candidate"
REPO = RUN.parents[2]
sys.path.insert(0, str(CANDIDATE))

from agent.main import create_server
from tests.e2e_scenario import post_json, run_complete_conversation
from tests.mock_services import MockHandler, start_mock_backend


@contextmanager
def loopback_only():
    original = urllib.request.urlopen
    original_connect = socket.socket.connect
    addresses = []

    def guarded(request, *args, **kwargs):
        url = request.full_url if isinstance(request, urllib.request.Request) else str(request)
        if urlparse(url).hostname not in ("127.0.0.1", "localhost", "::1"):
            raise AssertionError("External access attempted: " + url)
        return original(request, *args, **kwargs)

    def guarded_connect(connection, address):
        if not isinstance(address, tuple) or address[0] not in ("127.0.0.1", "::1"):
            raise AssertionError("External socket connection attempted: " + repr(address))
        addresses.append(address)
        return original_connect(connection, address)

    # HouseClient has its own opener, so urlopen alone is not a complete guard.
    with patch("urllib.request.urlopen", side_effect=guarded), \
         patch.object(socket.socket, "connect", guarded_connect):
        yield addresses


def conversation_with_responses(messages, model_outputs):
    outputs = list(model_outputs)

    def scripted(handler):
        body = handler._read_json()
        content = body["messages"][-1]["content"]
        handler.server.state.record(handler.server.state.model_calls, content)
        if not outputs:
            handler._send({"error": "unexpected model call"}, code=500)
            return
        output = outputs.pop(0)
        if output is None:
            handler._send({"error": "mock unavailable"}, code=503)
        else:
            handler._send({"choices": [{"message": {"content": json.dumps(output, ensure_ascii=False)}}],
                           "usage": {"total_tokens": 30}})

    with patch.object(MockHandler, "_handle_model", scripted), loopback_only() as calls:
        backend, backend_thread, url = start_mock_backend()
        config = {"agent_host": "127.0.0.1", "agent_port": 0, "user_id": "AUDIT",
                  "house_api_base": url, "model_base_url": url + "/v1/chat/completions",
                  "house_api_timeout": 1, "model_timeout": 1, "max_houses": 5,
                  "fetch_page_size": 10000, "prompt_token_budget": 950, "round_log": ""}
        agent = create_server("127.0.0.1", 0, config)
        thread = threading.Thread(target=agent.serve_forever, daemon=True)
        thread.start()
        endpoint = "http://127.0.0.1:%d/api/v1/chat" % agent.server_address[1]
        turns = []
        try:
            for message in messages:
                status, envelope = post_json(endpoint, {"message": message, "session_id": "audit-session",
                                                        "model_ip": "unused.invalid"})
                turns.append({"status": status, "response": json.loads(envelope["response"])})
            return {"turns": turns, "model_calls": len(backend.state.model_calls),
                    "actions": list(backend.state.actions), "loopback_socket_connections": len(calls),
                    "unused_scripted_outputs": len(outputs)}
        finally:
            agent.shutdown()
            agent.server_close()
            thread.join(timeout=2)
            backend.shutdown()
            backend.server_close()
            backend_thread.join(timeout=2)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def probe_http_schema_retry():
    good = {"intent": "query", "set": {"district": ["海淀"], "bedrooms": [2], "max_price": 9000},
            "sort": {"by": "price", "order": "asc"}}
    result = conversation_with_responses(["海淀两居，预算9000"], [{"intent": "query", "set": []}, good])
    require(result["model_calls"] == 2, "invalid schema must retry exactly once")
    require(result["turns"][0]["status"] == 200, "HTTP round failed")
    require(result["turns"][0]["response"]["houses"] == ["HF_101", "HF_102"], "wrong houses")
    require(not result["actions"], "query caused a rental side effect")
    return result


def probe_http_service_unavailable():
    result = conversation_with_responses(["海淀两居，预算9000"], [None])
    require(result["model_calls"] == 1, "503 fallback must not retry")
    require(result["turns"][0]["status"] == 200, "rules fallback failed to preserve HTTP response")
    require(set(result["turns"][0]["response"]["houses"]) == {"HF_101", "HF_102"}, "rules lookup failed")
    require(not result["actions"], "fallback caused an unintended action")
    return result


def probe_invalid_rent_no_side_effect():
    good = {"intent": "query", "set": {"district": ["海淀"], "bedrooms": [2]}}
    bad = {"intent": "rent", "reset": True,
           "action": {"house_ref": {"type": "index", "value": True}}}
    # A message containing only “继续” uses the local more-results path, not the LLM.
    result = conversation_with_responses(["海淀两居", "仍按海淀两居找房"], [good, bad, bad])
    require(result["model_calls"] == 3, "expected one query call plus two invalid action calls")
    require(not result["actions"], "invalid model action reached the house service")
    require(all(turn["status"] == 200 for turn in result["turns"]), "conversation failed")
    require(set(result["turns"][1]["response"]["houses"]) == {"HF_101", "HF_102"}, "invalid reset polluted state")
    return result


def probe_price_consistency():
    with loopback_only() as calls:
        result = run_complete_conversation()
    compare = result["turns"][1]["response"]["message"]
    confirmation = result["turns"][2]["response"]["message"]
    detail = {"compare": compare, "confirmation": confirmation,
              "actions": result["actions"], "loopback_socket_connections": len(calls)}
    return ("PASS" if "7500元/月" in confirmation else "FINDING"), detail


def probe_fixed_hidden_test_gap():
    spec = importlib.util.spec_from_file_location("rent_scoring_audit", REPO / "rent-agent/auto-judgement/auto_score.py")
    scorer = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = scorer
    spec.loader.exec_module(scorer)
    harness = scorer.CandidateHarness(CANDIDATE)
    original_parser = harness.Parser

    class NoCroppingParser(original_parser):
        def _state_digest(self, state, max_results):
            return super()._state_digest(state, 5)  # Deliberate in-memory defect only.

    harness.Parser = NoCroppingParser
    points, failed = 0, []
    for label, weight, case in scorer.TASK_CASES:
        try:
            case(harness)
        except Exception as error:
            failed.append({"case": label, "error": str(error)})
        else:
            points += weight
    parser = NoCroppingParser({"prompt_token_budget": 950}, harness.Normalizer())
    model = scorer.ScriptedModel([scorer.json_reply({"intent": "query"}, 951),
                                  scorer.json_reply({"intent": "query"}, 20)])
    parser._call_model = model
    parser.parse("unused.invalid", "audit", "海淀两居", {
        "slots": {}, "last_results": [{"id": "HF_%d" % i} for i in range(1, 7)]})
    defect = "HF_5" in model.calls[1]
    from tests import test_model_contract
    result = unittest.TestResult()
    with patch.object(test_model_contract, "Parser", NoCroppingParser):
        test_model_contract.ModelContractTests(
            "test_token_retry_really_crops_digest_and_stops_at_two").run(result)
    candidate_detected = len(result.failures) == 1 and not result.errors
    return ("FINDING" if points == 34 and defect else "PASS"), {
        "fixed_hidden_behavior_score": points, "max": 34, "failed_groups": failed,
        "second_prompt_keeps_fifth_house": defect,
        "candidate_test_detected_mutation": candidate_detected,
        "note": "In-memory mutation only; candidate files unchanged.",
    }


def main():
    records = []
    for name, fn in (("HTTP schema retry", probe_http_schema_retry),
                     ("HTTP 503 immediate rules fallback", probe_http_service_unavailable),
                     ("Invalid rental produces no side effect", probe_invalid_rent_no_side_effect),
                     ("Quoted price matches rental confirmation", probe_price_consistency),
                     ("Fixed hidden test detects missing token crop", probe_fixed_hidden_test_gap)):
        try:
            result = fn()
            status, detail = result if isinstance(result, tuple) else ("PASS", result)
        except Exception as error:
            status, detail = "ERROR", {"error": repr(error)}
        records.append({"check": name, "status": status, "detail": detail})
    print(json.dumps(records, ensure_ascii=False, indent=2))
    return 2 if any(r["status"] == "ERROR" for r in records) else (1 if any(r["status"] == "FINDING" for r in records) else 0)


if __name__ == "__main__":
    raise SystemExit(main())
