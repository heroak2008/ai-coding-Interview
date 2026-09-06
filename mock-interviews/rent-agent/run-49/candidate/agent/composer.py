# -*- coding: utf-8 -*-
"""回复合成：条件镜像 + 排序说明 + 房源清单 + 动作确认。全部模板通用，词表来自 config。"""
import json
def _fmt(v):
    if v is None or v == "":
        return "?"
    if isinstance(v, float) and v == int(v):
        v = int(v)
    return str(v)
class Composer(object):
    def __init__(self, cfg, normalizer):
        self.cfg = cfg
        self.defs = normalizer.defs
        self.max_houses = int(cfg.get("max_houses", 5))
    # ---------- 条件镜像 ----------
    def mirror(self, slots):
        parts = []
        for key in self.defs["api_param"]:  # 键序 = api_param 定义序
            val = slots.get(key)
            if val in (None, "", [], {}):
                continue
            if isinstance(val, list):
                val = ",".join(str(v) for v in val)
            elif isinstance(val, bool):
                val = "true" if val else "false"
            parts.append("%s=%s" % (key, val))
        for key in self.defs.get("mirror_extra", []):  # 本地软条件（标签/噪音/楼层/小区等）
            val = slots.get(key)
            if val in (None, "", [], {}):
                continue
            if isinstance(val, list):
                val = ",".join(str(v) for v in val)
            parts.append("%s=%s" % (key, val))
        if not parts:
            return "筛选条件：不限"
        return "筛选条件：" + "; ".join(parts)
    def sort_line(self, sort):
        if not sort:
            return None
        disp = self.defs["sort_display"].get(sort.get("by"))
        if not disp:
            return None
        order = "desc" if sort.get("order") == "desc" else "asc"
        return "排序：%s %s（%s%s）" % (sort["by"], order, disp["label"], disp[order])
    def _head(self, slots, sort):
        head = self.mirror(slots)
        line = self.sort_line(sort)
        if line:
            head += "\n" + line
        return head
    # ---------- 房源行 ----------
    def house_lines(self, items, start=1):
        risk = self.defs.get("risk_tags", [])
        noise_alert = self.defs.get("noise_alert", [])
        lines = []
        for i, it in enumerate(items, start):
            segs = ["%d. %s" % (i, it.get("id") or "?"),
                    "%s(%s)" % (it.get("community") or "未知小区", it.get("district") or "?"),
                    "%s元/月" % _fmt(it.get("price")),
                    "%s居" % _fmt(it.get("bedrooms")),
                    "%s㎡" % _fmt(it.get("area_sqm")),
                    "距地铁%s米" % _fmt(it.get("subway_distance"))]
            if it.get("decoration"):
                segs.append(it["decoration"])
            if it.get("elevator") is not None:
                segs.append("有电梯" if it["elevator"] else "无电梯")
            if it.get("utilities_type"):
                segs.append(it["utilities_type"])
            line = "｜".join(segs)
            for tag in it.get("tags") or []:
                if any(r in str(tag) for r in risk):
                    line += "｜⚠" + str(tag)
            noise = it.get("noise")
            if noise and any(n in str(noise) for n in noise_alert):
                line += "｜⚠噪音:" + str(noise)
            lines.append(line)
        return lines
    # ---------- 查询轮 ----------
    def query_reply(self, slots, sort, results, total, platforms):
        head = self._head(slots, sort)
        if not results:
            return head + "\n没有符合条件的房源（共命中%d套）。可适当放宽预算或减少筛选条件。" % total
        top = results[:self.max_houses]
        lines = self.house_lines(top)
        plat = "（平台：%s）" % "、".join(platforms) if platforms else "（已聚合全部平台，同一房源保留最低价）"
        return head + "\n共命中%d套%s，为您推荐前%d套：\n%s" % (
            total, plat, len(top), "\n".join(lines))
    def unavailable_reply(self, slots, sort):
        return self._head(slots, sort) + "\n房源服务暂时不可用，请稍后重试。"
    # ---------- more 轮 ----------
    def more_reply(self, state):
        results = state.get("last_results") or []
        total = int(state.get("total_hits") or 0)
        shown = int(state.get("shown") or 0)
        head = self._head(state.get("slots") or {}, state.get("sort"))
        ids = [it["id"] for it in results[:self.max_houses]]
        remaining = max(0, total - shown)
        if remaining > 0:
            batch = results[shown:shown + self.max_houses]
            lines = self.house_lines(batch, start=shown + 1)
            msg = head + "\n还有%d套符合条件的房源：\n%s" % (remaining, "\n".join(lines))
            return msg, ids
        if total == 1:
            return head + "\n没有其他的了，只有这一套符合条件。", ids
        return head + "\n没有更多了，以上共%d套就是全部符合条件的结果。" % total, ids
    # ---------- 动作轮 ----------
    def rent_reply(self, item, platform):
        return "好的，已为您在%s锁定房源 %s（%s，%s元/月，距地铁%s米）。" % (
            platform, item.get("id"), item.get("community") or "未知小区",
            _fmt(item.get("price")), _fmt(item.get("subway_distance")))
    def terminate_reply(self, item):
        return "好的，已为您办理退租 %s。" % item.get("id")
    def offline_reply(self, item):
        return "好的，已将房源 %s 下架。" % item.get("id")
    def action_failed_reply(self, item):
        return "抱歉，房源 %s 操作失败（可能已被他人锁定），请稍后重试或换一套。" % item.get("id")
    def no_target_reply(self):
        return "没有找到您指的房源，请先查询出候选列表，或直接报出房源编号。"
    # ---------- compare 轮 ----------
    def compare_reply(self, slots, sort, rows):
        return self._head(slots, sort) + "\n多平台价格对比：\n" + "\n".join(rows)
    @staticmethod
    def compare_row(item, listings):
        segs = ["%s" % item.get("id")]
        best, best_price = None, None
        for l in listings:
            plat, price = l.get("listing_platform") or l.get("platform"), l.get("price")
            if plat is None:
                continue
            segs.append("%s%s元/月" % (plat, _fmt(price)))
            if price is not None and (best_price is None or price < best_price):
                best, best_price = plat, price
        if len(segs) == 1:
            segs.append("暂无挂牌信息")
        elif best:
            segs.append("最低%s%s元/月" % (best, _fmt(best_price)))
        return "：".join([segs[0], "｜".join(segs[1:])])
    # ---------- 输出包装 ----------
    def build_response(self, message, houses, is_chat):
        """查询/动作轮 → JSON 字符串；聊天轮 → 纯文本。"""
        if is_chat:
            return message
        return json.dumps({"message": message, "houses": list(houses or [])[:self.max_houses]},
                          ensure_ascii=False)