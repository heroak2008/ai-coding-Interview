# -*- coding: utf-8 -*-

"""槽位归一与合并：canonical 槽位 ←→ API 参数、别名表、delta 合并、本地二次过滤。"""
import ast
import re
from agent import config as cfgmod
class Normalizer(object):
    def __init__(self):
        self.defs = cfgmod.load_slots()
    # ---------- delta 合并 ----------
    def merge(self, slots, delta):
        """把 LLM/规则的 delta 合并进现有 slots（返回新 dict）。"""
        merged = dict(slots)
        if delta.get("reset"):
            merged = {}
        for key in (delta.get("clear") or []):
            merged.pop(key, None)
        union = set(self.defs.get("union_slots") or [])
        for key, val in (delta.get("set") or {}).items():
            norm = self.normalize_value(key, val)
            if norm is None:
                if key in ("min_price", "max_price") and merged.get(key) is not None:
                    continue  # <price_floor 的幻觉价格（"租三个月"→3）不顶掉已有预算
                merged.pop(key, None)
            elif (key in union and isinstance(norm, list)
                  and isinstance(merged.get(key), list)):
                merged[key] = merged[key] + [v for v in norm if v not in merged[key]]
            else:
                merged[key] = norm
        self._guard_landmark_facility(merged)
        self._guard_line(merged)
        self._expand_tag_all(merged)
        # 合租单元数据里没有 bedrooms=1（合租单间按整套房记 2~4 居），
        # "合租单间"若生成了 bedrooms=1 会导致必然 0 命中，直接丢弃
        if merged.get("rental_type") == "合租" and merged.get("bedrooms") == [1]:
            merged.pop("bedrooms", None)
        return merged
    def _guard_line(self, merged):
        # subway_line 只认"数字+号线"（服务端按线路名精确过滤）；其他值（如"金融街"）
        # 是地标幻觉，进线路过滤必 0 命中 → 有"数字号线"就提取，否则降级为地标
        line = merged.get("subway_line")
        if not line:
            return
        m = re.search(r"(\d{1,2}号线)", str(line))
        if m:
            merged["subway_line"] = m.group(1)
            return
        merged.pop("subway_line", None)
        if not merged.get("landmark_near") and not merged.get("subway_station"):
            merged["landmark_near"] = str(line)
    def _guard_landmark_facility(self, merged):
        # “公园/学校附近”是设施偏好不是具体地标（真地标如“奥林匹克公园”保留走地标检索）
        ln = merged.get("landmark_near")
        if not ln:
            return
        ln = str(ln).strip()
        st = merged.get("subway_station")
        if st and (ln in str(st) or str(st) in ln):
            # landmark 与站名重复（“望京南”⊂“望京南站”）：留站名走 API 原生过滤
            merged.pop("landmark_near", None)
            return
        if ln.endswith("站"):
            # 站名（如“朝阳区双合站”）是地铁条件不是地标：转 subway_station 走 API 原生过滤；
            # landmarks 检索不认区前缀/带“站”名（实测“朝阳区双合站”→None），只会白查一次
            merged.pop("landmark_near", None)
            if not merged.get("subway_station"):
                st = self._norm_station(ln)
                if st:
                    merged["subway_station"] = st
            return
        for fac in sorted(self.defs.get("facility_tag_groups") or {}, key=len, reverse=True):
            if fac in ln:
                if len(ln.replace(fac, "")) <= 1:
                    merged.pop("landmark_near", None)
                    if not merged.get("nearby_facility"):
                        merged["nearby_facility"] = ln
                break
    def _expand_tag_all(self, merged):
        # 押一付一 → 硬条件 押一 AND 月付；组合名本身只用于回显（tag_all），不参与过滤
        combos = self.defs.get("tag_all_groups") or {}
        tm = merged.get("tag_must")
        if not tm:
            return
        for combo, atoms in combos.items():
            if combo in tm:
                tm = [t for t in tm if t != combo]
                for atom in atoms:
                    if atom not in tm:
                        tm.append(atom)
                ta = merged.setdefault("tag_all", [])
                if combo not in ta:
                    ta.append(combo)
        if tm:
            merged["tag_must"] = tm
        else:
            merged.pop("tag_must", None)
    def normalize_value(self, key, val):
        if key == "sort" or key == "action" or key == "intent":
            return None
        if key in ("tag_must", "tag_not", "noise_must", "noise_not"):
            # _norm_atom 已按"整体列表或单值"归一并去重，不能再进逐项分支（会双层嵌套）
            return self._norm_atom(key, val)
        is_list = key in self.defs["list_slots"]
        if is_list:
            if not isinstance(val, list):
                val = [val]
            out = []
            for v in val:
                v = self._norm_atom(key, v)
                if v is not None and v not in out:
                    out.append(v)
            return out or None
        val = self._norm_atom(key, val)
        if val is None or val == "":
            return None
        return val
    def _norm_atom(self, key, val):
        if key == "bedrooms":
            n = self._to_int(val)
            return n if n is not None else self.defs["number_words"].get(str(val).strip())
        if key == "district":
            return self._norm_district(val)
        if key in ("min_price", "max_price", "min_area", "max_area",
                   "max_subway_dist", "min_subway_dist", "commute_to_xierqi_max"):
            n = self._to_int(val)
            if key in ("min_price", "max_price"):
                floor = int(self.defs.get("price_floor", 300))
                if n is not None and n < floor:
                    return None  # 个位数"价格"是模型幻觉（"租三个月"→max_price=3），必 0 命中
            return n
        if key in ("tag_must", "tag_not"):
            groups = dict(self.defs.get("tag_groups") or {})
            groups.update(self.defs.get("tag_all_groups") or {})  # 押付组合名先放行，merge 末尾再展开成原子
            return [v for v in ([str(x).strip() for x in (val if isinstance(val, list) else [val])])
                    if v and v in groups] or None
        if key in ("noise_must", "noise_not"):
            allowed = set(self.defs.get("noise_values") or [])
            vals = [str(x).strip() for x in (val if isinstance(val, list) else [val])]
            keep = [v for v in vals if v in allowed]
            return keep or None
        if key == "elevator":
            return self._to_bool(val)
        if key == "platforms":
            return self._map_enum("platforms", val)
        if key in ("rental_type", "decoration", "orientation", "utilities_type"):
            return self._norm_enum(key, val)
        if key in ("community", "subway_line", "subway_station", "landmark_near",
                   "nearby_facility", "available_from_before"):
            s = val
            if isinstance(s, (list, tuple)):
                # LLM 偶尔回填列表（如 ["医院","菜市场"]），拼接为回显串
                s = "、".join(str(x).strip() for x in s if str(x).strip())
            else:
                s = str(s).strip() if s is not None else None
                if s and s[0] == "[" and s[-1] == "]":
                    # LLM 把列表当成字符串回填（"['公园']"）→ 还原成回显串
                    try:
                        parsed = ast.literal_eval(s)
                    except (ValueError, SyntaxError):
                        parsed = None
                    if isinstance(parsed, (list, tuple)):
                        s = "、".join(str(x).strip() for x in parsed if str(x).strip())
            if key == "available_from_before" and s:
                s = self._fix_year(s)
            if key == "subway_station" and s:
                s = self._norm_station(s)
            if key == "landmark_near" and s and s in (self.defs.get("landmark_stopwords") or []):
                return None  # “家/公司”等泛词不是地标
            return s or None
        if key == "viewing_time":
            v = str(val).strip()
            groups = self.defs.get("viewing_time_groups") or {}
            if v in groups:
                return v
            for gname, atoms in groups.items():
                if v in atoms:  # LLM 可能直接回填 tag 原文，如“仅周末看房”
                    return gname
            return None
        if key == "preferences":
            if isinstance(val, (list, tuple)):
                val = "、".join(str(x).strip() for x in val
                                if str(x).strip() and not str(x).startswith("{"))
            s = str(val).strip()
            if not s or s.startswith("{"):
                return None  # LLM 把整个条件 dict 回填进 preferences，别让它泄进镜像
            return s
        return None
    def _fix_year(self, s):
        # 房源 available_from 全在 2026 年后；旧年份（如 2023-12-31）必 0 命中，强制校正
        m = re.match(r"^(\d{4})[-/](%5Cd%7B1,2%7D)[-/](%5Cd%7B1,2%7D)", s)
        if not m:
            return s
        year = max(int(self.defs.get("default_year", 2026)), int(m.group(1)))
        return "%04d-%02d-%02d" % (year, int(m.group(2)), int(m.group(3)))
    def _norm_district(self, val):
        if not val:
            return None
        v = re.sub(r"[区市]$", "", str(val).strip())
        return v if v in self.defs["districts"] else None
    def _norm_station(self, s):
        # 服务端按站名精确匹配且值必须带"站"（如"立水桥站"）；站名不含区名前缀
        s = s.strip()
        for d in self.defs.get("districts") or []:
            if s.startswith(d + "区"):
                s = s[len(d) + 1:]
                break
        s = re.sub(r"地铁站$", "站", s)
        if not s.endswith("站"):
            s += "站"
        if len(s) <= 2:  # 基名≤1字（"站/近站/西站"）是截断幻觉，必 0 命中；"双合站"是真站名
            return None
        return s
    def _norm_enum(self, key, val):
        enum = self.defs["enums"].get(key, [])
        alias = self.defs["aliases"].get(key, {})
        v = str(val).strip()
        if v in enum:
            return v
        if v in alias:
            return alias[v]
        return None
    def _map_enum(self, key, val):
        table = dict(self.defs.get("aliases", {}).get(key, {}))
        for name in self.defs.get("platform_names", []):
            table.setdefault(name, name)
        v = str(val).strip()
        return table.get(v, v if v in table.values() else None)
    def _to_int(self, val):
        if isinstance(val, bool):
            return None
        if isinstance(val, (int, float)):
            return int(val)
        m = re.search(r"\d+", str(val))
        return int(m.group(0)) if m else None
    def _to_float(self, val):
        if isinstance(val, bool):
            return None
        if isinstance(val, (int, float)):
            return float(val)
        m = re.search(r"\d+(?:.\d+)?", str(val))
        return float(m.group(0)) if m else None
    def _to_bool(self, val):
        if isinstance(val, bool):
            return val
        v = str(val).strip().lower()
        if v in ("true", "1", "yes", "有", "有电梯", "是"):
            return True
        if v in ("false", "0", "no", "无", "没有", "否"):
            return False
        return None
    # ---------- 排序 ----------
    def canon_sort(self, raw):
        if not raw:
            return None
        by = str(raw.get("by", "")).strip()
        order = str(raw.get("order", "asc")).strip().lower()
        if by not in self.defs["sort_display"]:
            return None
        return {"by": by, "order": "desc" if order == "desc" else "asc"}
    def sort_field(self, by):
        return {"price": "price", "area": "area_sqm",
                "subway_distance": "subway_distance"}.get(by, "subway_distance")
    # ---------- 本地二次过滤（防 API 语义差异，全部内存计算） ----------
    def passes(self, item, slots):
        g = lambda *names: _field(item, names)
        if not self._eq_list(g("district"), slots.get("district")):
            return False
        if not self._eq_any(g("area"), slots.get("area")):
            return False
        beds = g("bedrooms")
        if slots.get("bedrooms") and (beds is None or int(beds) not in slots["bedrooms"]):
            return False
        if slots.get("rental_type") and g("rental_type") != slots["rental_type"]:
            return False
        if slots.get("decoration") and g("decoration") != slots["decoration"]:
            return False
        if slots.get("orientation") and g("orientation") != slots["orientation"]:
            return False
        if "elevator" in slots and slots["elevator"] is not None:
            if self._to_bool(g("elevator")) != slots["elevator"]:
                return False
        price = self._to_int(g("price"))
        if slots.get("min_price") is not None and (price is None or price < slots["min_price"]):
            return False
        if slots.get("max_price") is not None and (price is None or price > slots["max_price"]):
            return False
        sqm = self._to_float(g("area_sqm"))
        if slots.get("min_area") is not None and (sqm is None or sqm < slots["min_area"]):
            return False
        if slots.get("max_area") is not None and (sqm is None or sqm > slots["max_area"]):
            return False
        dist = self._to_int(g("subway_distance"))
        if slots.get("max_subway_dist") is not None:
            if dist is None or dist > slots["max_subway_dist"]:
                return False
        if slots.get("min_subway_dist") is not None:
            if dist is None or dist < slots["min_subway_dist"]:
                return False
        if slots.get("utilities_type") and g("utilities_type") != slots["utilities_type"]:
            return False
        line = slots.get("subway_line")
        if line:
            subway_str = g("subway") or ""
            if not re.search(r"(?<!\d)" + re.escape(str(line)) + r"(?!\d)", str(subway_str)):
                return False
        if slots.get("subway_station") and slots["subway_station"] not in (g("subway_station") or ""):
            return False
        if slots.get("community"):
            comm = g("community") or ""
            cv = slots["community"]
            if cv not in comm and comm not in cv:
                return False
        if slots.get("commute_to_xierqi_max") is not None:
            comm = self._to_int(g("commute_to_xierqi"))
            if comm is None or comm > slots["commute_to_xierqi_max"]:
                return False
        if slots.get("available_from_before"):
            af = g("available_from")
            if not af or str(af) > slots["available_from_before"]:
                return False
        tags = [str(t) for t in (g("tags") or [])]
        for grp in slots.get("tag_must") or []:
            want = self.defs.get("tag_groups", {}).get(grp) or [grp]
            if not any(any(w in t for w in want) for t in tags):
                return False
        for grp in slots.get("tag_not") or []:
            banned = self.defs.get("tag_groups", {}).get(grp) or [grp]
            if any(any(b in t for b in banned) for t in tags):
                return False
        vt = slots.get("viewing_time") or []
        if vt:
            groups = self.defs.get("viewing_time_groups") or {}
            want = []
            for name in vt:
                want.extend(groups.get(name) or [name])
            if not any(any(w in t for w in want) for t in tags):
                return False
        nf = slots.get("nearby_facility")
        if nf:
            wanted = set()
            for fac, atoms in (self.defs.get("facility_tag_groups") or {}).items():
                if fac in str(nf):
                    wanted.update(atoms)
            if wanted and not any(any(w in t for w in wanted) for t in tags):
                return False  # 设施词映射不到 tag（如“便利店”）时 wanted 为空 → 不过滤
        noise = g("noise") or ""
        if slots.get("noise_must") and noise not in slots["noise_must"]:
            return False
        if slots.get("noise_not") and noise in slots["noise_not"]:
            return False
        status = g("status")
        if status and status != "available":
            return False
        return True
    @staticmethod
    def _eq_any(value, allowed):
        if not allowed:
            return True
        if not value:
            return False
        return str(value) in [str(v) for v in allowed]
    def _eq_list(self, value, allowed):
        if not allowed:
            return True
        if not value:
            return False
        return self._eq_any(value, allowed)
    # ---------- house_ref 消解 ----------
    def resolve_house_ref(self, ref, state):
        if not ref:
            return None
        results = state.get("last_results") or []
        rtype = ref.get("type")
        val = ref.get("value")
        if rtype == "index":
            try:
                idx = int(val)
            except (TypeError, ValueError):
                idx = 0
            if idx < 0:  # -1 = 最后那套
                idx += len(results)
            if 0 <= idx < len(results):
                return results[idx]
            return results[0] if results else None
        if rtype == "id":
            for it in results:
                if it.get("id") == str(val):
                    return it
            return {"id": str(val or ""), "platform": ref.get("platform")}
        if rtype == "predicate":
            subset = [it for it in results if self.passes(it, ref.get("set") or {})]
            return subset[0] if subset else None
        return results[0] if results else None
    # ---------- 供 prompt 使用的紧凑状态 ----------
    def compact_slots(self, slots):
        return {k: v for k, v in slots.items() if v not in (None, "", [], {})}
    def fuzzy_preferences(self, message):
        """无过滤语义的偏好词（性价比/拎包入住…）→ 仅回显；长词优先去子串重复。"""
        hits = sorted({w for w in (self.defs.get("fuzzy_no_filter") or []) if w in message},
                      key=len, reverse=True)
        out = []
        for w in hits:
            if not any(w in o for o in out):
                out.append(w)
        return out or None
def _field(item, names):
    for n in names:
        if n in item and item[n] is not None:
            return item[n]
    return None
def compact_item(raw):
    """API 原始条目 → 紧凑结果条目（会话内保存/进入 prompt 的形态）。"""
    g = lambda *names: _field(raw, names)
    platform = g("platform", "listing_platform")
    return {
        "id": str(g("id", "house_id") or ""),
        "community": g("community") or "",
        "district": g("district") or "",
        "area": g("area") or "",
        "price": _to_int_val(g("price")),
        "bedrooms": _to_int_val(g("bedrooms")),
        "area_sqm": _to_float_val(g("area_sqm", "area")),
        "subway_distance": _to_int_val(g("subway_distance")),
        "subway": g("subway") or "",
        "subway_station": g("subway_station") or "",
        "decoration": g("decoration") or "",
        "rental_type": g("rental_type") or "",
        "orientation": g("orientation") or "",
        "elevator": _to_bool_val(g("elevator")),
        "utilities_type": g("utilities_type") or "",
        "platform": platform or "",
        "available_from": g("available_from") or "",
        "commute_to_xierqi": _to_int_val(g("commute_to_xierqi")),
        "tags": g("tags") or [],
        "noise": g("hidden_noise_level", "noise_level") or "",
        "floor": _to_int_val(g("floor")),
        "property_type": g("property_type") or "",
        "status": g("status") or "available",
    }
def _to_int_val(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None
def _to_float_val(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None
def _to_bool_val(v):
    if isinstance(v, bool):
        return v
    s = str(v).strip().lower()
    if s in ("true", "1", "yes", "有"):
        return True
    if s in ("false", "0", "no", "无"):
        return False
    return None
