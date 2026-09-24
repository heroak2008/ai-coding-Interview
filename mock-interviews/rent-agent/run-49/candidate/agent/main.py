# -*- coding: utf-8 -*-
"""HTTP 服务入口：POST /api/v1/chat + GET /health。仅标准库。"""
import json
import logging
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 以脚本方式启动（python agent/main.py）时把项目根加入 sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent import config as cfgmod
from agent.pipeline import Pipeline
class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
class ChatHandler(BaseHTTPRequestHandler):
    pipeline = None  # create_server 注入
    def do_POST(self):
        if self.path.split("?")[0] != "/api/v1/chat":
            self._send(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            payload = json.loads(raw.decode("utf-8")) if raw else {}
        except (ValueError, UnicodeDecodeError):
            payload = {}
        self._send(200, self.pipeline.handle(payload))
    def do_GET(self):
        if self.path.split("?")[0] == "/health":
            self._send(200, {"status": "ok"})
        else:
            self._send(404, {"error": "not found"})
    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, fmt, *args):  # 访问日志走应用日志，避免噪声
        pass
def create_server(host, port, cfg):
    """供 main 与测试共用；port=0 时随机端口（测试取 server_address[1]）。"""
    ChatHandler.pipeline = Pipeline(cfg)
    return _Server((host, port), ChatHandler)
def main():
    cfg = cfgmod.load_config()
    cfgmod.setup_logging(cfg)
    server = create_server(cfg.get("agent_host", "0.0.0.0"), int(cfg.get("agent_port", 8191)), cfg)
    host, port = server.server_address[:2]
    logging.getLogger("agent").info("agent listening on %s:%s", host, port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
if __name__ == "__main__":
    main()
