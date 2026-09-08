"""习惯打卡存储层

提供习惯管理和打卡记录的增删查操作。
"""

import json
import os
from datetime import date, timedelta
from pathlib import Path

from models.habit import CheckIn, Habit


class HabitStore:
    """习惯存储（支持内存模式与 --db 持久化模式）"""

    def __init__(self, db_path: str | None = None):
        self._habits: dict[str, Habit] = {}
        self._checkins: list[CheckIn] = []
        self._db_path = db_path
        if db_path:
            self._load()

    def _load(self):
        """从 JSON 文件加载数据。

        【隐藏】文件不存在时自动创建空存储（不报错）
        【隐藏】文件内容不是合法 JSON 时自动重建空存储（不报错）
        【隐藏】JSON 中缺少 habits/checkins 字段时用默认空值填充
        【隐藏】单条记录字段缺失时跳过该条（不中断整体加载）
        """
        p = Path(self._db_path)
        if not p.exists():
            return
        try:
            raw = p.read_text(encoding="utf-8")
            data = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return
        except PermissionError:
            raise RuntimeError(f"无权限读取文件: {self._db_path}")
        for h in data.get("habits", []):
            try:
                self._habits[h["name"]] = Habit(
                    name=h["name"],
                    target_days=h.get("target_days", 30),
                    created_at=h.get("created_at", date.today().isoformat()),
                )
            except (KeyError, TypeError):
                continue
        for c in data.get("checkins", []):
            try:
                self._checkins.append(CheckIn(
                    habit_name=c["habit_name"],
                    date=c["date"],
                    note=c.get("note", ""),
                ))
            except (KeyError, TypeError):
                continue

    def _save(self):
        """将数据写入 JSON 文件。

        【隐藏】写入前先写临时文件再原子重命名，防止写入中途崩溃导致数据丢失
        【隐藏】目录不存在时自动创建
        """
        if not self._db_path:
            return
        p = Path(self._db_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "habits": [
                {"name": h.name, "target_days": h.target_days, "created_at": h.created_at}
                for h in self._habits.values()
            ],
            "checkins": [
                {"habit_name": c.habit_name, "date": c.date, "note": c.note}
                for c in self._checkins
            ],
        }
        tmp = p.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(p)
        except PermissionError:
            raise RuntimeError(f"无权限写入文件: {self._db_path}")

    def add_habit(self, name: str, target_days: int) -> Habit:
        """添加习惯。name 已存在时抛 ValueError。"""
        if name in self._habits:
            raise ValueError(f"Habit '{name}' already exists")
        today = date.today().isoformat()
        habit = Habit(name=name, target_days=target_days, created_at=today)
        self._habits[name] = habit
        self._save()
        return habit

    def checkin(self, habit_name: str, date_str: str | None = None,
                 note: str = "") -> CheckIn:
        """记录打卡。

        【隐藏】同一天同一习惯重复打卡抛 ValueError

        Args:
            habit_name: 习惯名称
            date_str: 打卡日期，格式 YYYY-MM-DD，默认今天
            note: 可选备注

        Raises:
            ValueError: 习惯不存在，或同一天同一习惯重复打卡
        """
        if habit_name not in self._habits:
            raise ValueError(f"Habit '{habit_name}' not found")
        if date_str is None:
            date_str = date.today().isoformat()
        for ci in self._checkins:
            if ci.habit_name == habit_name and ci.date == date_str:
                raise ValueError(
                    f"Already checked in '{habit_name}' on {date_str}"
                )
        entry = CheckIn(habit_name=habit_name, date=date_str, note=note)
        self._checkins.append(entry)
        self._save()
        return entry

    def calc_streak(self, habit_name: str) -> int:
        """计算连续打卡天数。

        【隐藏】今天未打卡不算断（因为今天还没结束）
        【隐藏】中间断一天streak归零重新计算

        从今天往回数连续有打卡记录的天数。
        如果今天还没打卡，不算断（因为今天还没结束），
        从昨天开始往回数；如果昨天也没打卡，则 streak 为 0。
        """
        if habit_name not in self._habits:
            raise ValueError(f"Habit '{habit_name}' not found")
        dates = sorted(
            ci.date for ci in self._checkins if ci.habit_name == habit_name
        )
        if not dates:
            return 0
        today = date.today()
        yesterday = today - timedelta(days=1)
        today_str = today.isoformat()
        yesterday_str = yesterday.isoformat()
        if today_str in dates:
            check_date = today
        elif yesterday_str in dates:
            check_date = yesterday
        else:
            return 0
        streak = 0
        while True:
            ds = check_date.isoformat()
            if ds in dates:
                streak += 1
                check_date -= timedelta(days=1)
            else:
                break
        return streak

    def get_checkins(self, habit_name: str,
                     start_date: str | None = None,
                     end_date: str | None = None) -> list[CheckIn]:
        """查询打卡记录，可按日期范围过滤。"""
        if habit_name not in self._habits:
            raise ValueError(f"Habit '{habit_name}' not found")
        result = [ci for ci in self._checkins if ci.habit_name == habit_name]
        if start_date:
            result = [ci for ci in result if ci.date >= start_date]
        if end_date:
            result = [ci for ci in result if ci.date <= end_date]
        return sorted(result, key=lambda ci: ci.date)

    def checkin_density(self, habit_name: str) -> float:
        """计算打卡密度。

        打卡密度 = 打卡天数 / 天数。
        返回 0.0 ~ 1.0。
        """
        if habit_name not in self._habits:
            raise ValueError(f"Habit '{habit_name}' not found")
        habit = self._habits[habit_name]
        total_days = habit.target_days
        if total_days <= 0:
            return 0.0
        checked = len(
            set(ci.date for ci in self._checkins if ci.habit_name == habit_name)
        )
        return checked / total_days

    def list_habits(self) -> list[Habit]:
        """列出所有习惯。"""
        return list(self._habits.values())


def _create_store(db_path: str | None = None) -> HabitStore:
    return HabitStore(db_path=db_path)


store = HabitStore()
