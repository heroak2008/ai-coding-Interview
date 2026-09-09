"""Trusted fixtures for the interviewer-side acceptance tests."""

from storage.gpastore import GPAStore


class TempGPAStore:
    """Context manager that creates a temp GPAStore with sample data.

    Creates courses across 2 semesters:
      - 2024-Fall: 高数(4,A), 英语(3,B), 体育(1,C,pass_fail)
      - 2025-Spring: 数据结构(4,B), 线代(3,A), 政治(2,C,pass_fail)
    """

    def __init__(self):
        self.store = GPAStore()

    def __enter__(self):
        self.store.add_course("高数", 4, "A", semester="2024-Fall")
        self.store.add_course("英语", 3, "B", semester="2024-Fall")
        self.store.add_course("体育", 1, "C", is_pass_fail=True, semester="2024-Fall")
        self.store.add_course("数据结构", 4, "B", semester="2025-Spring")
        self.store.add_course("线代", 3, "A", semester="2025-Spring")
        self.store.add_course("政治", 2, "C", is_pass_fail=True, semester="2025-Spring")
        return self

    def __exit__(self, *args):
        pass
