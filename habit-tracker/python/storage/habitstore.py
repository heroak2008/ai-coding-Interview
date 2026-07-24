"""习惯打卡存储层

提供习惯管理和打卡记录的增删查操作。已完整实现，无需修改。
"""

from datetime import date, timedelta

from models.habit import CheckIn, Habit


class HabitStore:
    """内存习惯存储"""

    def __init__(self):
        self._habits: dict[str, Habit] = {}
        self._checkins: list[CheckIn] = []

    def add_habit(self, name: str, target_days: int) -> Habit:
        """添加习惯。name 已存在时抛 ValueError。"""
        if name in self._habits:
            raise ValueError(f"Habit '{name}' already exists")
        today = date.today().isoformat()
        habit = Habit(name=name, target_days=target_days, created_at=today)
        self._habits[name] = habit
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

    def completion_rate(self, habit_name: str) -> float:
        """计算完成率。

        【隐藏】完成率分母是从创建日到今天的天数，而非target_days

        完成率 = 打卡天数 / 从创建日到今天的天数（含两端）。
        返回 0.0 ~ 1.0。
        """
        if habit_name not in self._habits:
            raise ValueError(f"Habit '{habit_name}' not found")
        habit = self._habits[habit_name]
        created = date.fromisoformat(habit.created_at)
        today = date.today()
        total_days = (today - created).days + 1
        if total_days <= 0:
            return 0.0
        checked = len(
            set(ci.date for ci in self._checkins if ci.habit_name == habit_name)
        )
        return checked / total_days

    def list_habits(self) -> list[Habit]:
        """列出所有习惯。"""
        return list(self._habits.values())


store = HabitStore()