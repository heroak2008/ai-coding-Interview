"""Trusted fixtures for the interviewer-side acceptance tests."""

from datetime import date, timedelta

from storage.habitstore import HabitStore


class TempHabitStore:
    """Context manager that creates a temp HabitStore with sample data.

    Creates 3 habits:
      - 背单词 (target 30, created 10 days ago, 7 checkins)
      - 运动   (target 21, created 5 days ago, 3 checkins)
      - 早睡   (target 14, created 3 days ago, 0 checkins)
    """

    def __init__(self):
        self.store = HabitStore()

    def __enter__(self):
        today = date.today()
        ten_days_ago = (today - timedelta(days=10)).isoformat()
        five_days_ago = (today - timedelta(days=5)).isoformat()
        three_days_ago = (today - timedelta(days=3)).isoformat()

        self.store._habits["背单词"] = __import__("models.habit", fromlist=["Habit"]).Habit(
            name="背单词", target_days=30, created_at=ten_days_ago
        )
        self.store._habits["运动"] = __import__("models.habit", fromlist=["Habit"]).Habit(
            name="运动", target_days=21, created_at=five_days_ago
        )
        self.store._habits["早睡"] = __import__("models.habit", fromlist=["Habit"]).Habit(
            name="早睡", target_days=14, created_at=three_days_ago
        )

        CheckIn = __import__("models.habit", fromlist=["CheckIn"]).CheckIn
        for i in range(7):
            d = (today - timedelta(days=6 - i)).isoformat()
            self.store._checkins.append(CheckIn(habit_name="背单词", date=d))
        for i in range(3):
            d = (today - timedelta(days=2 - i)).isoformat()
            self.store._checkins.append(CheckIn(habit_name="运动", date=d))

        return self

    def __exit__(self, *args):
        pass
