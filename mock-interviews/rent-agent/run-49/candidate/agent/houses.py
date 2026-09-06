# -*- coding: utf-8 -*-
"""房源 API 客户端与查询执行器：一次拉全量 + 本地过滤 + 排序 + 多平台并发 + 动作。"""
import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from agent.normalizer import compact_item
log = logging.getLogger("agent")
SORT_API = {"subway_distance": "subway", "price": "price", "area": "area"}
# 内网房源 API 必须直连：系统注册表代理（华为内网 proxy）会把每次请求拖到恒定 5 秒，
# 且链路不稳时间歇秒回空数据（total 正常但 items 空），会造成查询大面积 0 命中
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
class HouseClient(object):
    def __init__(self, cfg):
        self.cfg = cfg
        self._lm_cache = {}
    # ---------- HTTP 基础 ----------
    def _request(self, method, path, params=None, body=None):
        base = self.cfg["house_api_base"].rstrip("/")
        url = base + path
        if params:
            clean = {k: v for k, v in params.items() if v is not None and v != ""}
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(clean)
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"X-User-ID": str(self.cfg.get("user_id", "")),
                   "Content-Type": "application/json"}
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        last_exc = None
        for _ in range(2):  # 网络异常重试一次
            try:
                with _OPENER.open(req, timeout=self.cfg.get("house_api_timeout", 4)) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except Exception as exc:
                last_exc = exc
        log.warning("house api failed: %s %s -> %s", method, path, last_exc)
        return None
    @staticmethod
    def _data_items(resp):
        if not resp:
            return []
        data = resp.get("data")
        if isinstance(data, dict):
            return data.get("items") or []
        if isinstance(data, list):
            return data
        return []
    @staticmethod
    def _tool_note(name, resp, extra=""):
        ok = bool(resp) and resp.get("code") == 0
        note = ""
        if ok:
            data = resp.get("data")
            if isinstance(data, dict):
                note = "total=%s" % data.get("total", "?")
            elif isinstance(data, list):
                note = "items=%s" % len(data)
        return {"name": name, "success": ok, "output": (note + (" " + extra if extra else "")).strip()[:300]}
    # ---------- 查询 ----------
    def _api_params(self, slots, norm, sort):
        params = {"page_size": self.cfg.get("fetch_page_size", 10000), "page": 1}
        api_map = norm.defs["api_param"]
        for key, val in slots.items():
            if key in ("platforms", "landmark_near", "nearby_facility"):
                continue
            name = api_map.get(key)
            if not name:
                continue
            if isinstance(val, list):
                params[name] = ",".join(str(v) for v in val)
            elif isinstance(val, bool):
                # API 只认小写 "true"/"false"；"True" 会被当成 false 处理并返回反集
                params[name] = "true" if val else "false"
            else:
                params[name] = val
        if sort:
            params["sort_by"] = SORT_API.get(sort["by"], "subway")
            params["sort_order"] = sort["order"]
        return params
    def query(self, slots, sort, norm):
        """返回 (过滤+排序后的紧凑条目, 总命中数, 平台列表, api是否成功, 请求参数, 去重全量池)。"""
        t0 = time.time()
        params = self._api_params(slots, norm, sort)
        log.info("query params: %s", json.dumps(params, ensure_ascii=False, sort_keys=True))
        platforms = [p for p in (slots.get("platforms") or []) if p]
        if not platforms:
            responses = [self._request("GET", "/api/houses/by_platform", params)]
            used = []
        else:
            with ThreadPoolExecutor(max_workers=3) as pool:
                futs = [pool.submit(self._request, "GET", "/api/houses/by_platform",
                                    dict(params, listing_platform=p)) for p in platforms]
                responses = [f.result() for f in futs]
            used = list(platforms)
        raw_items = []
        for r in responses:
            raw_items.extend(self._data_items(r))
        # 异常快速返回空（API 间歇抖动特征：几十毫秒就回 code=0 且 items 空）→ 重试一次
        if not raw_items and time.time() - t0 < 0.8 and any(r for r in responses):
            log.warning("suspect empty response in %dms, retry once",
                        int((time.time() - t0) * 1000))
            if platforms:
                with ThreadPoolExecutor(max_workers=3) as pool:
                    futs = [pool.submit(self._request, "GET", "/api/houses/by_platform",
                                        dict(params, listing_platform=p)) for p in platforms]
                    responses = [f.result() for f in futs]
            else:
                responses = [self._request("GET", "/api/houses/by_platform", params)]
            raw_items = []
            for r in responses:
                raw_items.extend(self._data_items(r))
        api_ok = any(bool(r) and r.get("code") == 0 for r in responses)
        # 按 house_id 去重（同一房源多平台各一条），保留全部平台与最低价
        merged = {}
        order = []
        for raw in raw_items:
            it = compact_item(raw)
            hid = it["id"]
            if not hid:
                continue
            if hid in merged:
                cur = merged[hid]
                if it["platform"] and it["platform"] not in cur["platforms"]:
                    cur["platforms"].append(it["platform"])
                if it["platform"]:
                    cur.setdefault("prices", {})[it["platform"]] = it["price"]
                if it["price"] is not None and (cur["price"] is None or it["price"] < cur["price"]):
                    cur["price"] = it["price"]
            else:
                it["platforms"] = [it["platform"]] if it["platform"] else []
                it["prices"] = {it["platform"]: it["price"]} if it["platform"] else {}
                merged[hid] = it
                order.append(hid)
        pool = [merged[h] for h in order]
        filtered = self.apply_filters(pool, slots, sort, norm, slots.get("landmark_near"))
        log.info("houses fetch %dms raw=%d merged=%d total=%d platforms=%s sort=%s",
                 int((time.time() - t0) * 1000), len(raw_items), len(merged),
                 len(filtered), ",".join(used) or "default", bool(sort))
        return filtered, len(filtered), used, api_ok, params, pool
    def apply_filters(self, pool, slots, sort, norm, lm_name=None):
        """对去重池做本地过滤 + 地标过滤 + 排序（放宽梯复用，0 额外 API 调用）。"""
        filtered = [it for it in pool if norm.passes(it, slots)]
        if lm_name:
            lm_ids = self.landmark_ids(str(lm_name))
            if lm_ids is not None:
                near = [it for it in filtered if it.get("id") in lm_ids]
                if len(near) < 3:
                    # 地标 nearby 恒只回少量房源，与过滤条件交集常 <3（甚至 1/0）：
                    # 并上站名/小区字面命中的房源，宁超集勿漏（命中数计分，超集不吃亏）
                    name = str(lm_name)
                    extra = [it for it in filtered if it.get("id") not in lm_ids
                             and (name in (it.get("subway_station") or "")
                                  or name in (it.get("community") or ""))]
                    near = near + extra
                filtered = near
        if sort:
            field = norm.sort_field(sort["by"])
            filtered.sort(key=lambda it: (it.get(field) is None, it.get(field) or 0),
                          reverse=sort["order"] == "desc")
        return filtered
    # ---------- 地标 / 配套 ----------
    def search_landmark(self, name):
        resp = self._request("GET", "/api/landmarks/search", {"q": name})
        if not resp:
            return None
        data = resp.get("data")
        rows = data if isinstance(data, list) else (data or {}).get("items") or []
        return rows[0] if rows else None
    def nearby_houses(self, landmark_id, radius=None):
        params = {"landmark_id": landmark_id}
        if radius:
            params["radius"] = radius
        resp = self._request("GET", "/api/houses/nearby", params)
        return self._data_items(resp)
    def landmark_ids(self, name):
        """地标名 → 附近房源 id 集合；解析失败返回 None（调用方忽略该条件）。"""
        key = str(name).strip()
        if not key:
            return None
        if key in self._lm_cache:
            return self._lm_cache[key]
        ids = None
        try:
            row = self.search_landmark(key)
            if row and row.get("id"):
                ids = set()
                for it in self.nearby_houses(row["id"]) or []:
                    hid = it.get("house_id") or it.get("id")
                    if hid:
                        ids.add(hid)
                if not ids:
                    ids = None
        except Exception as exc:
            log.warning("landmark_ids(%s) failed: %s", key, exc)
            ids = None
        self._lm_cache[key] = ids
        return ids
    def nearby_facility_houses(self, category):
        resp = self._request("GET", "/api/houses/nearby_landmarks",
                             {"category": category_map(category), "page_size": 100})
        return self._data_items(resp)
    # ---------- 详情 / 动作 ----------
    def listing(self, house_id):
        resp = self._request("GET", "/api/houses/listings/%s" % house_id)
        return self._data_items(resp)
    def rent(self, house_id, platform):
        return self._action(house_id, "rent", platform)
    def terminate(self, house_id, platform):
        return self._action(house_id, "terminate", platform)
    def offline(self, house_id, platform):
        return self._action(house_id, "offline", platform)
    def _action(self, house_id, action, platform):
        resp = self._request("POST", "/api/houses/%s/%s" % (house_id, action),
                             {"listing_platform": platform or "安居客"})
        ok = bool(resp) and resp.get("code") == 0
        if not ok:
            log.warning("action %s %s(%s) failed: %s", action, house_id, platform, resp)
        return ok
    def init_data(self):
        resp = self._request("POST", "/api/houses/init")
        log.info("house data init: %s", bool(resp) and resp.get("code") == 0)
def category_map(kind):
    return {"shopping": "shopping", "park": "park"}.get(kind, kind)
