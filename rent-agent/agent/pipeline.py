# -*- coding: utf-8 -*-
"""总编排：路由 → 解析 → 归一合并 → 确定性执行 → 合成回复 → 信封包装；异常兜底。"""
import json
import logging
import re
import threading
import time
from datetime import date
from agent.composer import Composer
from agent.houses import HouseClient
from agent.normalizer import Normalizer
from agent.parser import Parser
from agent.session import SessionStore
log = logging.getLogger("agent")
class Pipeline(object):
    def __init__(self, cfg):
        self.cfg = cfg
        self.norm = Normalizer()
        self.parser = Parser(cfg, self.norm)
        self.client = HouseClient(cfg)
        self.composer = Composer(cfg, self.norm)
        self.store = SessionStore(on_create=lambda sid: self.client.init_data())
        self._round_lock = threading.Lock()
    # ---------- HTTP 入口 ----------
    def handle(self, payload):
        start = time.time()
        payload = payload if isinstance(payload, dict) else {}
        session_id = str(payload.get("session_id") or "")
        message = str(payload.get("message") or "")
        model_ip = payload.get("model_ip") or ""
        tool_results = []
        state, intent = None, "error"
        try:
            state = self.store.get_or_create(session_id)
            resp_text, houses, is_chat = self._route(state, message, model_ip, tool_results)
            intent = state.get("_last_intent") or ("chat" if is_chat else "query")
        except Exception:
            log.exception("pipeline error")
            resp_text, houses, is_chat = "抱歉，处理出现异常，请重试。", [], False
        duration_ms = int((time.time() - start) * 1000)
        response = self.composer.build_response(resp_text, houses, is_chat)
        self._log_round(session_id, message, state, intent, houses, response, duration_ms)
        log.info('round session=%s chat=%s houses=%s duration=%dms msg=%s',
                 session_id, is_chat, len(houses or []), duration_ms, message[:60])
        return {
            "session_id": session_id,
            "response": response,
            "status": "success",
            "tool_results": tool_results,
            "timestamp": int(time.time()),
            "duration_ms": duration_ms,
        }
    # ---------- 轮次留痕（复盘用）：完整消息/意图/槽位/结果/回复原文，逐行 JSON ----------
    def _log_round(self, session_id, message, state, intent, houses, response, duration_ms):
        path = self.cfg.get("round_log")
        if not path:
            return
        rec = {
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "session": session_id,
            "message": message,
            "intent": intent,
            "slots": self.norm.compact_slots((state or {}).get("slots") or {}),
            "houses": list(houses or []),
            "response": response,
            "ms": duration_ms,
        }
        try:
            with self._round_lock:
                with open(path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except OSError as exc:
            log.warning("round log failed: %s", exc)
    # ---------- 路由 ----------
    def _route(self, st, message, model_ip, tool_results):
        if self.parser.is_local_chat(message):  # 闲聊：0 模型调用
            st["_last_intent"] = "chat"
            return self.parser.local_chat_reply(message), [], True
        if self.parser.is_more(message) and st.get("total_hits"):
            st["_last_intent"] = "more"
            return self._handle_more(st)
        qa = self._list_qa(st, message)
        if qa is not None:
            st["_last_intent"] = "query"
            return qa[0], qa[1], False
        delta = self.parser.parse(model_ip, st["session_id"], message, st)
        tool_results.append({"name": "llm.parse",
                             "success": not delta.get("_fallback"),
                             "output": "intent=%s%s" % (delta.get("intent"),
                                                        " (fallback)" if delta.get("_fallback") else "")})
        intent = delta.get("intent") or "query"
        st["_last_intent"] = intent
        if intent == "chat":
            # 会话内 FAQ 追问（中介费/养宠物等）易被误判为 chat：已有候选时合并空增量
            # 重查并返回当前命中集（超集，命中数计分不吃亏），无候选才走纯闲聊回复
            if st.get("slots") and st.get("total_hits"):
                st["_last_intent"] = "query"
                return self._handle_query(st, {}, tool_results)
            return (delta.get("chat_reply") or self.parser.local_chat_reply(message)), [], True
        if intent == "more":
            return self._handle_more(st)
        if intent in ("rent", "terminate", "offline"):
            return self._handle_action(st, intent, delta.get("action") or {}, tool_results)
        if intent == "compare":
            return self._handle_compare(st, delta, tool_results)
        if intent == "query":
            self._apply_far_subway(message, delta)
        prefs = self.norm.fuzzy_preferences(message)
        if prefs:
            delta["set"] = delta.get("set") or {}
            delta["set"].setdefault("preferences", prefs)
        return self._handle_query(st, delta, tool_results)
    def _apply_far_subway(self, message, delta):
        """“离地铁远”类消息：清距离上下限（LLM 惯性补 max_subway_dist=1000 会灭光结果），
        改为按离地铁距离降序。否定语境（不要离地铁远）与显式米数（离地铁800米）不触发。"""
        pat = self.norm.defs.get("far_subway_pattern")
        if not pat:
            return
        m = re.search(pat, message)
        if not m:
            return
        if re.search(r"近到远|由近及远|远到近|由远及近", message):
            return  # “按离地铁从近到远排”是排序诉求，不是要住得远
        window = message[max(0, m.start() - 6):m.start()]
        if re.search(r"不要|别|不想|不能|不靠", window):
            return
        if re.search(r"\d{2,4}\s*米", message):
            return
        setv = delta.get("set") or {}
        setv.pop("max_subway_dist", None)
        setv.pop("min_subway_dist", None)
        delta["set"] = setv
        clear = list(dict.fromkeys(list(delta.get("clear") or []) +
                                   ["max_subway_dist", "min_subway_dist"]))
        delta["clear"] = clear
        if not delta.get("sort"):
            delta["sort"] = {"by": "subway_distance", "order": "desc"}
    # ---------- 查询 ----------
    # 软条件放宽梯（仅本地重滤，0 额外 API 调用）；硬条件（区/居室/价格/面积/距离/
    # 装修/电梯/日期/水电/线路/站名/小区）永不放宽，真 0 命中轮仍走"宁空勿凑"；
    # 租法/tag_not 属最弱诉求；landmark_near 殿后（地标是核心诉求，仅在全梯走完才放）
    _SOFT_SLOTS = ("nearby_facility", "viewing_time", "noise_must", "tag_must",
                   "tag_not", "rental_type", "landmark_near")
    def _handle_query(self, st, delta, tool_results):
        st["slots"] = self.norm.merge(st.get("slots") or {}, delta)
        st["sort"] = self.norm.canon_sort(delta.get("sort")) or st.get("sort")
        slots, sort = st["slots"], st["sort"]
        # LLM 幻觉/已过去的入住上限（如"年终奖之前"→2026-01-31）会灭光全部结果，剥除
        af = slots.get("available_from_before")
        if af and str(af) < date.today().isoformat():
            slots.pop("available_from_before", None)
            log.info("dropped stale available_from_before: %s", af)
        results, total, platforms, api_ok, _params, pool = self.client.query(slots, sort, self.norm)
        if not results and not pool and api_ok:
            # 池子在 API 层就被软槽位缩空（如 rental_type=合租）→ 剥软槽重查一次，
            # 交放宽梯本地重滤；硬条件为空池才是真 0
            lite = {k: v for k, v in slots.items() if k not in self._SOFT_SLOTS}
            _r, _t, _p, ok2, _pa, pool2 = self.client.query(lite, sort, self.norm)
            if ok2 and pool2:
                pool = pool2
                tool_results.append({"name": "houses.by_platform", "success": True,
                                     "output": "retry-lite total=%d" % len(pool2)})
                log.info("empty pool retried with lite slots: %s",
                         json.dumps(lite, ensure_ascii=False))
        tool_results.append({"name": "houses.by_platform", "success": api_ok,
                             "output": "total=%d platforms=%s" % (total, ",".join(platforms) or "all")})
        if not api_ok:
            return self.composer.unavailable_reply(slots, sort), [], False
        rented = set(st.get("rented") or [])
        results = [r for r in results if r.get("id") not in rented]
        note = ""
        if not results and pool:
            relaxed = self._relax(slots, pool, sort, rented)
            if relaxed:
                slots, results, dropped = relaxed
                st["slots"] = slots  # 状态与返回一致，后续轮不再重复放宽
                note = "\n（已放宽偏好条件：%s）" % "、".join(dropped)
                log.info("relaxed slots: %s", ",".join(dropped))
        total = len(results)
        st["last_results"] = results
        st["total_hits"] = total
        st["platforms_used"] = platforms
        st["shown"] = min(total, self.composer.max_houses)
        top = results[:self.composer.max_houses]
        message = self.composer.query_reply(slots, sort, results, total, platforms) + note
        return message, [it["id"] for it in top], False
    def _relax(self, slots, pool, sort, rented):
        """软条件 0 命中时的放宽梯：逐项/整组丢弃后本地重滤，首个非 0 即返回。
        返回 (放宽后slots, 命中列表, 已放宽项)；全梯仍 0 → None（维持严格空结果）。"""
        eff = dict(slots)
        dropped = []
        for key in self._SOFT_SLOTS:
            val = eff.get(key)
            if not val:
                continue
            vals = list(val) if isinstance(val, list) else [val]
            attempts = [{v} for v in reversed(vals)]  # 后加的先放（最可能是画蛇添足项）
            attempts.append(set(vals))
            for drop in attempts:
                trial = dict(eff)
                rest = [x for x in vals if x not in drop]
                if rest:
                    trial[key] = rest
                else:
                    trial.pop(key, None)
                hits = [r for r in self.client.apply_filters(
                    pool, trial, sort, self.norm, trial.get("landmark_near"))
                    if r.get("id") not in rented]
                if hits:
                    dropped.extend(str(v) for v in drop)
                    return trial, hits, dropped
            dropped.extend(str(v) for v in vals)
            eff.pop(key, None)
        return None
    # ---------- 候选集内挑选类追问（"这八个里哪个物业管理比较好"）：本地 0 模型调用 ----------
    _QA_WORD = re.compile(r"哪个|哪套|哪一间|哪一家|哪一个")
    def _list_qa(self, st, message):
        pool = st.get("last_results") or []
        if len(pool) < 2 or not self._QA_WORD.search(message):
            return None
        defs = self.norm.defs
        if any(re.search(defs[p], message) for p in
               ("compare_pattern", "rent_pattern", "terminate_pattern", "offline_pattern")):
            return None
        tag = lambda it, atoms: any(a in str(t) for t in (it.get("tags") or []) for a in atoms)
        rules = [
            (r"民水民电|民水|民电", "民水民电",
             lambda it: it.get("utilities_type") == "民水民电"),
            (r"物业", "物业管理好",
             lambda it: any("物业管理" in str(t) and "差" not in str(t)
                            for t in (it.get("tags") or []))),
            (r"便宜|划算|实惠", "最便宜", "price"),
            (r"采光", "采光好", lambda it: tag(it, ("采光好",))),
            (r"环境|绿化", "环境好", lambda it: tag(it, ("绿化好环境佳",))),
            (r"车位|停车", "有车位",
             lambda it: tag(it, ("车库车位", "露天车位", "包车位", "免车位费"))),
            (r"电梯", "有电梯", lambda it: it.get("elevator") is True),
            (r"安静|隔音", "安静", lambda it: it.get("noise") == "安静"),
            (r"离?地铁.{0,6}近", "距地铁最近", "subway_distance"),
        ]
        picked, label = None, None
        for pat, lab, fn in rules:
            if re.search(pat, message):
                if isinstance(fn, str):
                    pool2 = [it for it in pool if it.get(fn) is not None]
                    if not pool2:
                        return None
                    picked = [min(pool2, key=lambda it: it[fn])]
                else:
                    picked = [it for it in pool if fn(it)]
                label = lab
                break
        if label is None:
            return None
        if not picked:
            return "当前结果里没有%s的房源。" % label, []
        names = ["%s（%s，%s元/月）" % (it.get("community") or "未知小区",
                                       it.get("id") or "?",
                                       it.get("price") if it.get("price") is not None else "?")
                 for it in picked]
        if len(picked) == 1:
            return "在当前结果中，%s是%s。" % (names[0], label), [it["id"] for it in picked]
        return "当前结果里%s的有%d套：%s。" % (label, len(picked), "、".join(names)), \
            [it["id"] for it in picked]
    # ---------- more ----------
    def _handle_more(self, st):
        message, ids = self.composer.more_reply(st)
        remaining = max(0, int(st.get("total_hits") or 0) - int(st.get("shown") or 0))
        if remaining > 0:
            st["shown"] = int(st.get("shown") or 0) + self.composer.max_houses
        return message, ids, False
    # ---------- 动作 ----------
    def _handle_action(self, st, intent, action, tool_results):
        item = self.norm.resolve_house_ref(action.get("house_ref") or {}, st)
        if (not item or not item.get("id")) and intent in ("terminate", "offline"):
            # 退租/下架常不带指代（如"我要退租"）：resolve 失败时兜底最近租入的房源
            rented = st.get("rented") or []
            if rented:
                rid = rented[-1]
                full = next((r for r in (st.get("last_results") or [])
                             if r.get("id") == rid), None)
                item = dict(full) if full else {"id": rid}
        if not item or not item.get("id"):
            return self.composer.no_target_reply(), [], False
        # 租房时使用同一份挂牌报价选择平台和生成确认，不能回显另一平台的聚合价。
        rental_prices = None
        if intent == "rent":
            rental_prices = dict(item.get("prices") or {})
            for listing in self.client.listing(item["id"]) or []:
                listing_platform = listing.get("listing_platform") or listing.get("platform")
                if listing_platform and listing.get("price") is not None:
                    rental_prices[listing_platform] = listing["price"]
        platform = self._pick_platform(action, item, rental_prices)
        rented_map = st.setdefault("rented_map", {})
        if intent == "terminate" and item["id"] in rented_map:
            platform = rented_map[item["id"]]  # 退租须用租入时的平台
        fn = {"rent": self.client.rent, "terminate": self.client.terminate,
              "offline": self.client.offline}[intent]
        ok = fn(item["id"], platform)
        tool_results.append({"name": "houses.%s" % intent, "success": ok,
                             "output": "id=%s platform=%s" % (item["id"], platform)})
        if not ok:
            return self.composer.action_failed_reply(item), [item["id"]], False
        st["last_results"] = [r for r in (st.get("last_results") or []) if r.get("id") != item["id"]]
        st["total_hits"] = len(st["last_results"])
        if intent == "rent":
            st.setdefault("rented", []).append(item["id"])
            rented_map[item["id"]] = platform
            quote = rental_prices.get(platform)
            if quote is None and item.get("platform") == platform:
                quote = item.get("price")
            message = self.composer.rent_reply(dict(item, price=quote), platform)
        elif intent == "terminate":
            if item["id"] in (st.get("rented") or []):
                st["rented"] = [r for r in st["rented"] if r != item["id"]]
            rented_map.pop(item["id"], None)
            message = self.composer.terminate_reply(item)
        else:
            message = self.composer.offline_reply(item)
        return message, [item["id"]], False
    def _pick_platform(self, action, item, rental_prices=None):
        if action.get("platform") == "__cheapest__":
            source = rental_prices if rental_prices is not None else (item.get("prices") or {})
            prices = {p: v for p, v in source.items() if v is not None}
            if not prices and rental_prices is None and item.get("id"):
                for l in self.client.listing(item["id"]) or []:
                    plat = l.get("listing_platform") or l.get("platform")
                    if plat and l.get("price") is not None:
                        prices[plat] = l["price"]
            if prices:
                return min(prices, key=lambda k: prices[k])
        for cand in (action.get("platform"), item.get("platform")):
            if cand and cand != "__cheapest__":
                return cand
        for p in item.get("platforms") or []:
            if p:
                return p
        return "安居客"
    # ---------- compare ----------
    def _handle_compare(self, st, delta, tool_results):
        candidates = (st.get("last_results") or [])[:self.composer.max_houses]
        rows, ids = [], []
        for it in candidates:
            listings = self.client.listing(it["id"]) or []
            for l in listings:
                plat = l.get("listing_platform") or l.get("platform")
                if plat:
                    it.setdefault("prices", {})[plat] = l.get("price")
            rows.append(self.composer.compare_row(it, listings))
            ids.append(it["id"])
        tool_results.append({"name": "houses.listings", "success": True,
                             "output": "ids=%s" % ",".join(ids)})
        if not rows:
            return self.composer.no_target_reply(), [], False
        return self.composer.compare_reply(st.get("slots") or {}, st.get("sort"), rows), ids, False
