"""In-process HTTP mocks for the LLM and house service."""

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse


HOUSES = [
    {
        "house_id": "HF_101",
        "community": "清河家园",
        "district": "海淀",
        "area": "清河",
        "price": 7600,
        "bedrooms": 2,
        "area_sqm": 68.0,
        "subway_distance": 500,
        "subway": "8号线",
        "subway_station": "永泰庄站",
        "decoration": "精装",
        "rental_type": "整租",
        "orientation": "朝南",
        "elevator": True,
        "utilities_type": "民水民电",
        "listing_platform": "安居客",
        "available_from": "2026-09-01",
        "tags": ["采光好"],
        "hidden_noise_level": "安静",
        "status": "available",
    },
    {
        "house_id": "HF_102",
        "community": "西二旗铭科苑",
        "district": "海淀",
        "area": "西二旗",
        "price": 8200,
        "bedrooms": 2,
        "area_sqm": 72.0,
        "subway_distance": 300,
        "subway": "13号线",
        "subway_station": "西二旗站",
        "decoration": "简装",
        "rental_type": "整租",
        "orientation": "南北",
        "elevator": True,
        "utilities_type": "民水民电",
        "listing_platform": "安居客",
        "available_from": "2026-09-01",
        "tags": [],
        "hidden_noise_level": "安静",
        "status": "available",
    },
    {
        "house_id": "HF_999",
        "community": "望京花园",
        "district": "朝阳",
        "area": "望京",
        "price": 7000,
        "bedrooms": 2,
        "area_sqm": 70.0,
        "subway_distance": 200,
        "listing_platform": "安居客",
        "status": "available",
    },
]


LISTINGS = {
    "HF_101": [
        {"house_id": "HF_101", "listing_platform": "链家", "price": 7500},
        {"house_id": "HF_101", "listing_platform": "安居客", "price": 7600},
        {"house_id": "HF_101", "listing_platform": "58同城", "price": 7700},
    ],
    "HF_102": [
        {"house_id": "HF_102", "listing_platform": "链家", "price": 8300},
        {"house_id": "HF_102", "listing_platform": "安居客", "price": 8200},
        {"house_id": "HF_102", "listing_platform": "58同城", "price": 8400},
    ],
}


class MockState(object):
    def __init__(self):
        self.lock = threading.Lock()
        self.model_calls = []
        self.house_calls = []
        self.actions = []

    def record(self, collection, value):
        with self.lock:
            collection.append(value)


class MockBackend(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address):
        self.state = MockState()
        super(MockBackend, self).__init__(address, MockHandler)


class MockHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/v1/chat/completions":
            self._handle_model()
            return
        if parsed.path == "/api/houses/init":
            self.server.state.record(self.server.state.house_calls, "init")
            self._send({"code": 0, "message": "success", "data": {}})
            return
        match = re.fullmatch(r"/api/houses/(HF_\d+)/(rent|terminate|offline)", parsed.path)
        if match:
            action = {
                "house_id": match.group(1),
                "action": match.group(2),
                "query": parsed.query,
            }
            self.server.state.record(self.server.state.actions, action)
            self._send({"code": 0, "message": "success", "data": action})
            return
        self._send({"code": 404, "message": "not found", "data": None}, code=404)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/houses/by_platform":
            self.server.state.record(self.server.state.house_calls, "query")
            self._send({
                "code": 0,
                "message": "success",
                "data": {"total": len(HOUSES), "items": HOUSES},
            })
            return
        match = re.fullmatch(r"/api/houses/listings/(HF_\d+)", parsed.path)
        if match:
            house_id = match.group(1)
            self.server.state.record(self.server.state.house_calls, "listing:" + house_id)
            rows = LISTINGS.get(house_id, [])
            self._send({
                "code": 0,
                "message": "success",
                "data": {"total": len(rows), "items": rows},
            })
            return
        self._send({"code": 404, "message": "not found", "data": None}, code=404)

    def _handle_model(self):
        body = self._read_json()
        messages = body.get("messages") if isinstance(body, dict) else []
        content = ((messages or [{}])[-1].get("content") or "")
        self.server.state.record(self.server.state.model_calls, content)
        if "比一比" in content:
            delta = {"intent": "compare", "set": {}, "clear": [], "reset": False}
        elif "租第一套" in content:
            delta = {
                "intent": "rent",
                "set": {},
                "clear": [],
                "reset": False,
                "action": {
                    "house_ref": {"type": "index", "value": 0},
                    "platform": "__cheapest__",
                },
            }
        else:
            delta = {
                "intent": "query",
                "set": {
                    "district": ["海淀"],
                    "bedrooms": [2],
                    "max_price": 9000,
                    "max_subway_dist": 800,
                },
                "clear": [],
                "reset": False,
                "sort": {"by": "price", "order": "asc"},
            }
        self._send({
            "choices": [{
                "message": {"role": "assistant", "content": json.dumps(delta, ensure_ascii=False)},
                "finish_reason": "stop",
            }],
            "usage": {"prompt_tokens": 80, "completion_tokens": 40, "total_tokens": 120},
        })

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw.decode("utf-8"))

    def _send(self, value, code=200):
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass


def start_mock_backend():
    server = MockBackend(("127.0.0.1", 0))
    thread = threading.Thread(target=server.serve_forever)
    thread.daemon = True
    thread.start()
    base_url = "http://127.0.0.1:%d" % server.server_address[1]
    return server, thread, base_url

