# -*- coding: utf-8 -*-
"""消息解析：本地路由判定 → LLM 解析（每轮最多两次）→ 正则规则兜底。"""
import json
import logging
import re
import urllib.request
log = logging.getLogger("agent")
class Parser(object):
    def __init__(self, cfg, normalizer):
        self.cfg = cfg
        self.norm = normalizer
        self.defs = normalizer.defs
        from agent import config as cfgmod
        self.system_prompt = cfgmod.load_system_prompt()
    # ---------- 本地路由（0 模型调用） ----------
    # 纯寒暄字符白名单：整条消息只由这些字符组成 → 一定是闲聊，本地直接应答。
    # 含数字/地名/需求词（如"西二旗""找房子"）不在表内，照常走 LLM，绝不误伤查询。
    _CHAT_CHARS = re.compile(
        r'^[你好您嗨哈喽hiOKok在么吗嗯哦噢嘿哇呀啊啦嘻诶的行了是呀'
        r'谢谢感谢多辛苦麻烦有劳再见拜拜回次晚没事抱歉对起意打扰不客气用'
        r'!！?？。，,~～.\s]+$')
    def is_local_chat(self, message):
        if any(re.search(p, message, re.IGNORECASE) for p in self.defs["chat_patterns"]):
            return True
        return bool(self._CHAT_CHARS.match(message.strip()))
    def is_more(self, message):
        # 带具体条件的"还有…"（如"还有朝阳区的两居吗"）是新查询，交给 LLM
        if re.search(r"[0-9一二两三四五六]\s*[居室]|元|平|米|号线|装修|电梯", message):
            return False
        return any(p in message for p in self.defs["more_patterns"])
    def local_chat_reply(self, message):
        if re.search(r"谢谢|感谢|多谢|辛苦|麻烦", message):
            return "不客气！祝您早日找到心仪的家。"
        if re.search(r"你是谁|你能做什么|你会什么|介绍", message):
            return "我是您的智能租房助手，可以按区域、预算、居室、地铁距离等条件帮您筛选房源、比价，并直接为您办理租房。"
        return "您好！我是您的租房助手，告诉我区域、预算、居室数等需求，我来帮您找房子。"
    # ---------- 解析入口 ----------
    def parse(self, model_ip, session_id, message, state):
        """只向后传递校验后的指令；所有重试原因共享两次调用上限。"""
        digest = self._state_digest(state, 5)  # 与 max_houses 对齐：用户最多只见 5 套
        suffix = ""
        budget = self.cfg.get("prompt_token_budget", 950)
        failure_reason = "invalid_json"
        for attempt in range(2):
            raw, usage = self._call_model(model_ip, session_id, digest + "\n[用户]" + message + suffix)
            if usage:
                log.info("model usage: %s", usage)
            if raw is None:
                failure_reason = "model_unavailable"
                break  # 网络/服务失败 → 规则兜底
            delta = self._extract_json(raw)
            if delta is not None:
                delta = self._validate_delta(delta)
                failure_reason = "invalid_schema"
            else:
                failure_reason = "invalid_json"
            if delta is not None:
                # 首次超预算才裁剪重试一次；第二次直接收下有效解析（重试本身也耗时间片）
                if attempt == 0 and (usage or {}).get("total_tokens", 0) > budget:
                    digest = self._state_digest(state, 3)  # 超预算：裁剪状态重试
                    continue
                return delta
            suffix = "（禁止思考过程，直接输出JSON）"
        delta = rules_parse(message, self.defs)
        delta["_fallback"] = True
        delta["_fallback_reason"] = failure_reason
        delta["_attempts"] = attempt + 1
        return delta

    def _validate_delta(self, value):
        """校验协议形状及枚举；条件值归一化仍由 Normalizer 负责。"""
        defaults = {"intent": "query", "set": {}, "clear": [], "reset": False,
                    "sort": {}, "action": {}, "chat_reply": ""}
        if not isinstance(value, dict) or not set(value) <= set(defaults):
            return None
        intent = value.get("intent")
        if not isinstance(intent, str) or intent not in (
                "query", "chat", "more", "compare", "rent", "terminate", "offline"):
            return None
        delta = dict(defaults, **value)
        for key, expected_type in (("set", dict), ("clear", list), ("sort", dict),
                                   ("action", dict), ("chat_reply", str), ("reset", bool)):
            if type(delta[key]) is not expected_type:
                return None

        defs = self.norm.defs
        allowed_slots = (set(defs.get("api_param", {})) | set(defs.get("local_only", []))
                         | set(defs.get("mirror_extra", [])))
        if not set(delta["set"]) <= allowed_slots:
            return None
        if any(not isinstance(key, str) or key not in allowed_slots for key in delta["clear"]):
            return None
        delta["clear"] = list(dict.fromkeys(delta["clear"]))

        sort = delta["sort"]
        if sort and (set(sort) != {"by", "order"}
                     or sort["by"] not in ("subway_distance", "price", "area")
                     or sort["order"] not in ("asc", "desc")):
            return None
        action = delta["action"]
        if intent in ("rent", "terminate", "offline") or action:
            if not self._valid_action(action, allowed_slots):
                return None
        return delta

    @staticmethod
    def _valid_action(action, allowed_slots):
        if not set(action) <= {"house_ref", "platform"}:
            return False
        if "platform" in action and action["platform"] not in ("链家", "安居客", "58同城", "__cheapest__"):
            return False
        ref = action.get("house_ref")
        if not isinstance(ref, dict):
            return False
        kind = ref.get("type")
        if kind == "index":
            return (set(ref) == {"type", "value"} and type(ref["value"]) is int
                    and ref["value"] >= -1)
        if kind == "id":
            return (set(ref) == {"type", "value"} and isinstance(ref["value"], str)
                    and re.fullmatch(r"HF_[0-9]+", ref["value"]) is not None)
        if kind == "predicate":
            return (set(ref) == {"type", "set"} and isinstance(ref["set"], dict)
                    and set(ref["set"]) <= allowed_slots)
        return False

    def _state_digest(self, state, max_results):
        # 紧凑行式（id 小区 价格）替代 JSON 对象：每条省约一半 token，5 条省约 60
        results = ["%s %s %s" % (it.get("id"), it.get("community"), it.get("price"))
                   for it in (state.get("last_results") or [])[:max_results]]
        payload = {"slots": self.norm.compact_slots(state.get("slots") or {}),
                   "list": results, "rented": state.get("rented", [])}
        return "[状态]" + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    def _call_model(self, model_ip, session_id, user_content):
        if self.cfg.get("model_base_url"):
            url = self.cfg["model_base_url"]
        else:
            if not model_ip:
                return None, None
            url = "http://%s:%s%s" % (model_ip, self.cfg.get("model_port", 8888),
                                      self.cfg.get("model_path", "/v1/chat/completions"))
        body = json.dumps({
            "model": "",
            "messages": [{"role": "system", "content": self.system_prompt},
                         {"role": "user", "content": user_content + "\n/no_think"}],
            "stream": False,
            "temperature": 0.1,
            "max_tokens": 500,
        }).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={
            "Content-Type": "application/json",
            "Session-ID": session_id or "",
        }, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.cfg.get("model_timeout", 60)) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            log.warning("model call failed: %s", exc)
            return None, None
        try:
            choice = (data.get("choices") or [{}])[0]
            content = (choice.get("message") or {}).get("content")
            log.info("model finish=%s out_len=%s", choice.get("finish_reason"),
                     len(content or ""))
        except (KeyError, IndexError, TypeError):
            return None, None
        return content, data.get("usage") or {}
    @staticmethod
    def _extract_json(text):
        if not text:
            return None
        # 剥离 （用拼接避免源码里出现字面标签）
        open_tag, close_tag = "<" + "think" + ">", "</" + "think" + ">"
        if open_tag in text and close_tag in text:
            text = text.split(close_tag, 1)[1]
        elif open_tag in text:
            text = ""
        t = text
        t = t.replace("```json", "").replace("```", "")
        # 不能从顶层数组中截出一个对象，伪装成合法指令。
        if t.lstrip().startswith("["):
            return None
        start, end = t.find("{"), t.rfind("}")
        if start < 0 or end <= start:
            return None
        try:
            data = json.loads(t[start:end + 1])
        except ValueError:
            return None
        return data if isinstance(data, dict) else None
# ==================== 正则规则兜底解析 ====================
def _num(defs, s):
    if s is None:
        return None
    s = str(s)
    if s.isdigit():
        return int(s)
    return defs.get("number_words", {}).get(s)
def rules_parse(message, defs):
    """LLM 不可用时的词典正则解析（覆盖常见表达）。"""
    setv = {}
    # 行政区
    hits = [d for d in defs["districts"] if re.search(re.escape(d) + "[区市]?", message)]
    if hits:
        setv["district"] = hits
    # 居室数：先试多值（"一两居室"→[1,2]，"两到三居"→[2,3]），再退单值
    multi = None
    for pat in defs.get("bedrooms_multi_patterns") or []:
        m = re.search(pat, message)
        if m:
            a, b = _num(defs, m.group(1)), _num(defs, m.group(2))
            if a and b:
                multi = sorted({a, b})
                break
    if multi:
        setv["bedrooms"] = multi
    else:
        m = re.search(defs["bedrooms_pattern"], message)
        if m:
            n = _num(defs, m.group(1))
            if n:
                setv["bedrooms"] = [n]
    # 小区名
    m = re.search(defs.get("community_pattern", r"(?!)"), message)
    if m:
        setv["community"] = m.group(1)
    # 枚举槽位（先长别名后枚举原词，避免"精装修"匹配不上）
    for slot in ("rental_type", "decoration", "orientation", "utilities_type"):
        aliases = defs["aliases"].get(slot, {})
        for alias in sorted(aliases, key=len, reverse=True):
            if alias in message:
                setv[slot] = aliases[alias]
                break
        else:
            for canon in defs["enums"].get(slot, []):
                if canon in message:
                    setv[slot] = canon
                    break
    # 电梯（先判否定）
    if re.search(defs["elevator_false"], message):
        setv["elevator"] = False
    elif re.search(defs["elevator_true"], message):
        setv["elevator"] = True
    # 字符串槽位（与数值槽位分开，值不是数字）
    for slot, pats in (defs.get("string_patterns") or {}).items():
        for pat in pats:
            m = re.search(pat, message)
            if m:
                setv[slot] = m.group(1)
                break
    # 室友数量："有室友最好只有1个" → 合租，总居室 = 室友数 + 1（自己一间）
    m = re.search(defs.get("roommate_pattern", "(?!)"), message)
    if m:
        n = _num(defs, m.group(1))
        if n:
            setv["rental_type"] = "合租"
            setv["bedrooms"] = [n + 1]
    # 标签需求（月付/包宽带等）、看房时间与噪音偏好
    for group, pat in (defs.get("tag_patterns") or {}).items():
        if re.search(pat, message):
            setv.setdefault("tag_must", []).append(group)
    for group, pat in (defs.get("viewing_time_patterns") or {}).items():
        if re.search(pat, message):
            setv.setdefault("viewing_time", []).append(group)
    for group, pat in (defs.get("noise_not_patterns") or {}).items():
        if re.search(pat, message):
            setv.setdefault("noise_not", []).append(group)
    for group, pat in (defs.get("noise_must_patterns") or {}).items():
        if re.search(pat, message):
            setv.setdefault("noise_must", []).append(group)
    # 数值槽位：显式数字优先于模糊预设；min_* 先匹配，已匹配的文本片段不再供给其他槽位
    # （避免"租金3000元以上 预算5000"把 3000 同时误判为 max_price）
    claimed = []
    # 区间（"1800到2500"/"20到30平"）优先：一次匹配产出 min/max 两个槽位并占位，
    # 防止后面的单值模式把同一个数字重复消费
    for rp in defs.get("range_patterns") or []:
        m = re.search(rp["pattern"], message)
        if m and str(m.group(1)).isdigit() and str(m.group(2)).isdigit():
            lo, hi = int(m.group(1)), int(m.group(2))
            if lo > hi:
                lo, hi = hi, lo
            claimed.append(m.span())
            setv[rp["min"]] = lo
            setv[rp["max"]] = hi
    slot_order = sorted(defs["numeric_patterns"], key=lambda s: 0 if s.startswith("min_") else 1)
    for slot in slot_order:
        for pat in defs["numeric_patterns"][slot]:
            taken = None
            for m in re.finditer(pat, message):
                span = m.span()
                if any(span[0] < e and s < span[1] for s, e in claimed):
                    continue
                taken = m
                break
            if taken:
                num = str(taken.group(1))
                if not num.isdigit():
                    break  # 正则误捕获非数字（如站名），放弃该槽位，绝不能崩
                claimed.append(taken.span())
                setv[slot] = int(num)
                break
    for preset in defs["presets"]:
        if preset["slot"] not in setv and re.search(preset["pattern"], message):
            setv[preset["slot"]] = preset["value"]
    # 入住日期
    m = re.search(defs["date_pattern"], message)
    if m and "available_from_before" not in setv:
        setv["available_from_before"] = "%04d-%02d-%02d" % (
            defs.get("default_year", 2026), int(m.group(1)), int(m.group(2)))
    # 地标/设施/平台
    m = re.search(defs["landmark_pattern"], message)
    if m and m.group(1) != "地铁":
        setv["landmark_near"] = m.group(1)
    # 周边设施：中文设施词长词优先，命中即转 nearby_facility（merge 里会与 landmark 互斥校正）
    facs = [f for f in sorted(defs.get("facility_tag_groups") or {}, key=len, reverse=True)
            if f in message]
    if facs:
        facs.sort(key=message.find)  # 按出现顺序回显
        setv["nearby_facility"] = "、".join(facs)
    platforms = [p for p in defs["platform_names"] if p in message]
    if platforms:
        setv["platforms"] = platforms
    # 意图与动作（compare 放最后判断："选最便宜平台租这套"需 rent 优先）
    intent, action = "query", {}
    if re.search(defs["terminate_pattern"], message):
        intent = "terminate"
    elif re.search(defs["offline_pattern"], message):
        intent = "offline"
    elif re.search(defs["rent_pattern"], message):
        intent = "rent"
    elif re.search(defs.get("compare_pattern", "(?!)"), message):
        intent = "compare"
    if intent in ("rent", "terminate", "offline"):
        action = _house_ref_from_message(message, defs)
        if intent != "rent":
            action = {}
        elif re.search(defs.get("cheapest_platform_pattern", "(?!)"), message):
            action["platform"] = "__cheapest__"  # 用户要求用最便宜的平台租
    # 排序
    sort = None
    for rule in defs["sort_rules"]:
        if any(re.search(p, message) for p in rule["patterns"]):
            order = rule["order"]
            if re.search(defs["order_hint_desc"], message):
                order = "desc"
            elif re.search(defs["order_hint_asc"], message):
                order = "asc"
            sort = {"by": rule["by"], "order": order}
            break
    if intent == "query" and not setv and not sort and not re.search(defs["more_patterns"][0], message):
        return {"intent": "chat", "chat_reply": "请告诉我您的租房需求，比如区域、预算、居室数。"}
    delta = {"intent": intent, "set": setv, "clear": [], "reset": False}
    if re.search(defs.get("reset_pattern", "(?!)"), message):
        delta["reset"] = True  # "换个条件：海淀两居"→清掉上一轮全部槽位再套用新条件
    if sort:
        delta["sort"] = sort
    if action:
        delta["action"] = action
    return delta
def _house_ref_from_message(message, defs):
    m = re.search(defs["house_ref_patterns"]["id"], message, re.IGNORECASE)
    if m:
        hid = m.group(1).upper().replace("HF", "HF_") if not m.group(1).upper().startswith("HF_") \
            else m.group(1).upper()
        return {"house_ref": {"type": "id", "value": hid}}
    m = re.search(defs["house_ref_patterns"]["index"], message)
    if m:
        g1 = m.group(1)
        if g1:
            n = _num(defs, g1) or 1
            return {"house_ref": {"type": "index", "value": n - 1}}
        if "最后" in m.group(0):
            return {"house_ref": {"type": "index", "value": -1}}
        return {"house_ref": {"type": "index", "value": 0}}
    return {"house_ref": {"type": "index", "value": 0}}
