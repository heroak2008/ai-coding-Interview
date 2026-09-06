# -*- coding: utf-8 -*-

"""配置加载：config/config.json + 环境变量覆盖。"""
import json
import logging
import os
import time
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CONFIG_PATH = os.path.join(_ROOT, "config", "config.json")
SLOTS_PATH = os.path.join(_ROOT, "config", "slots.json")
SYSTEM_PROMPT_PATH = os.path.join(_ROOT, "config", "system_prompt.txt")

# 每次启动生成独立日志文件（agent-.log / rounds-.jsonl），避免多次运行互相混淆

_RUN_TS = time.strftime("%Y%m%d-%H%M%S")
_PLACEHOLDER_USER = "REPLACE_WITH_USER_ID"
def load_config():
    with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    # 环境变量覆盖（部署/本地调试切换无需改文件）
    if os.environ.get("AGENT_USER_ID"):
        cfg["user_id"] = os.environ["AGENT_USER_ID"]
    if os.environ.get("HOUSE_API_BASE"):
        cfg["house_api_base"] = os.environ["HOUSE_API_BASE"]
    if os.environ.get("AGENT_PORT"):
        cfg["agent_port"] = int(os.environ["AGENT_PORT"])
    if os.environ.get("AGENT_HOST"):
        cfg["agent_host"] = os.environ["AGENT_HOST"]
    # 本地调试：MODEL_BASE_URL 整体取代 http://{model_ip}:{model_port}{model_path}
    cfg["model_base_url"] = os.environ.get("MODEL_BASE_URL") or None
    round_log = str(cfg.get("round_log") or "")
    if round_log:
        root, ext = os.path.splitext(round_log)
        cfg["round_log"] = "%s-%s%s" % (root, _RUN_TS, ext or ".jsonl")
    return cfg
def load_slots():
    with open(SLOTS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)
def load_system_prompt():
    with open(SYSTEM_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read().strip()
def setup_logging(cfg):
    log_dir = os.path.join(_ROOT, cfg.get("log_dir", "logs"))
    if not os.path.isdir(log_dir):
        os.makedirs(log_dir)
    log_file = os.path.join(log_dir, "agent-%s.log" % _RUN_TS)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    logging.getLogger("agent").info("log file: %s", log_file)
    uid = str(cfg.get("user_id") or "")
    if not uid or uid == _PLACEHOLDER_USER:
        logging.warning("config.user_id 未填（占位/空）：房源接口接受任意非空 ID，可直接运行；"
                        "建议改成个人标识，便于与他人的数据隔离排查。")
    return logging.getLogger("agent")
