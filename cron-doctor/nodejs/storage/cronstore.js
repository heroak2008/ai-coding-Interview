/**
 * crontab 解析层
 *
 * 封装 crontab 文件读取与结构化解析。已完整实现，无需修改。
 *
 * 本层只负责"分字段 + 名字归一化"，不校验范围、不展开 */5/范围/列表、
 * 不算触发时间——这些都在命令层实现。
 */

const fs = require("fs");
const path = require("path");
const { CronEntry } = require("../models/entry");

// @宏 → 等效 5 字段（分 时 日 月 周）
const MACROS = {
    "@yearly":   ["0", "0", "1", "1", "*"],
    "@annually": ["0", "0", "1", "1", "*"],
    "@monthly":  ["0", "0", "1", "*", "*"],
    "@weekly":   ["0", "0", "*", "*", "0"],
    "@daily":    ["0", "0", "*", "*", "*"],
    "@hourly":   ["0", "*", "*", "*", "*"],
};

const MONTH_NAMES = {
    jan: "1", feb: "2", mar: "3", apr: "4", may: "5", jun: "6",
    jul: "7", aug: "8", sep: "9", oct: "10", nov: "11", dec: "12",
};
const DOW_NAMES = {
    sun: "0", mon: "1", tue: "2", wed: "3",
    thu: "4", fri: "5", sat: "6",
};

function normalizeNames(field, names) {
    if (!field || Object.keys(names).length === 0) return field;
    const keys = Object.keys(names).map((k) => k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    const pattern = new RegExp("\\b(" + keys.join("|") + ")\\b", "gi");
    return field.replace(pattern, (m) => names[m.toLowerCase()]);
}

class CronStore {
    /** 加载 crontab 文件并返回结构化条目列表。 */
    load(filepath) {
        const resolved = path.resolve(filepath);
        if (!fs.existsSync(resolved)) {
            throw new Error(`File not found: ${resolved}`);
        }

        const content = fs.readFileSync(resolved, "utf-8");
        const lines = content.split("\n").map((l) => l.trim()).filter((l) => l && !l.startsWith("#"));

        const entries = [];
        for (const line of lines) {
            const entry = this._parseLine(line);
            if (entry) entries.push(entry);
        }

        if (entries.length === 0) {
            throw new Error("No valid crontab entries found");
        }
        return entries;
    }

    _parseLine(line) {
        if (line.startsWith("@")) {
            return this._parseMacro(line);
        }

        // 5 字段 + 命令（命令可含空格，故最多切 6 段）
        const parts = line.split(/\s+/, 6);
        if (parts.length < 6) {
            throw new Error(`Invalid crontab line (need 5 fields + command): ${line}`);
        }

        const [minute, hour, dom, month, dow, command] = parts;
        return new CronEntry(
            minute,
            hour,
            dom,
            normalizeNames(month, MONTH_NAMES),
            normalizeNames(dow, DOW_NAMES),
            command,
            line,
            null,
        );
    }

    _parseMacro(line) {
        const parts = line.split(/\s+/, 2);
        const macro = parts[0].toLowerCase();
        const command = parts.length > 1 ? parts[1] : "";

        if (macro === "@reboot") {
            return new CronEntry("", "", "", "", "", command, line, "@reboot");
        }

        if (macro in MACROS) {
            const [mMin, mHr, mDom, mMon, mDow] = MACROS[macro];
            return new CronEntry(mMin, mHr, mDom, mMon, mDow, command, line, macro);
        }

        throw new Error(`Unknown cron macro: ${macro}`);
    }
}

// 全局存储实例
const store = new CronStore();

module.exports = { CronStore, store };
