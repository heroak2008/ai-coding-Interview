"""Reusable three-turn end-to-end conversation for tests and local demo."""

import json
import threading
import urllib.request

from agent.main import create_server
from tests.mock_services import start_mock_backend


MESSAGES = [
    "帮我找海淀两居，预算9000以内，离地铁800米内，按租金从低到高。",
    "把这两套的不同平台价格比一比。",
    "那就用最便宜的平台租第一套。",
]


def post_json(url, payload):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=3) as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def run_complete_conversation():
    backend, backend_thread, backend_url = start_mock_backend()
    config = {
        "agent_host": "127.0.0.1",
        "agent_port": 0,
        "user_id": "E2E_TEST",
        "house_api_base": backend_url,
        "model_base_url": backend_url + "/v1/chat/completions",
        "house_api_timeout": 1,
        "model_timeout": 1,
        "max_houses": 5,
        "fetch_page_size": 10000,
        "prompt_token_budget": 950,
        "round_log": "",
    }
    agent = create_server("127.0.0.1", 0, config)
    agent_thread = threading.Thread(target=agent.serve_forever)
    agent_thread.daemon = True
    agent_thread.start()
    endpoint = "http://127.0.0.1:%d/api/v1/chat" % agent.server_address[1]
    turns = []
    try:
        for message in MESSAGES:
            status, envelope = post_json(endpoint, {
                "model_ip": "unused.invalid",
                "session_id": "conversation-1",
                "message": message,
            })
            turns.append({
                "user": message,
                "status": status,
                "envelope": envelope,
                "response": json.loads(envelope["response"]),
            })
        return {
            "turns": turns,
            "model_calls": len(backend.state.model_calls),
            "house_calls": list(backend.state.house_calls),
            "actions": list(backend.state.actions),
        }
    finally:
        agent.shutdown()
        agent.server_close()
        agent_thread.join(timeout=2)
        backend.shutdown()
        backend.server_close()
        backend_thread.join(timeout=2)

