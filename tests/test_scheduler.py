import unittest
from datetime import date
from src.scheduler import is_task_due_today

class TestScheduler(unittest.TestCase):

    def test_daily_task(self):
        task = {"id": "t1", "period_type": "day", "date": "*", "time": "09:00"}
        self.assertTrue(is_task_due_today(task, date(2026, 8, 10)))

    def test_weekly_task(self):
        # 2026-08-10 is a Monday (ISO weekday = 1)
        task_mon = {"id": "t2", "period_type": "week", "date": "1", "time": "09:00"}
        task_tue = {"id": "t3", "period_type": "week", "date": "2", "time": "09:00"}
        self.assertTrue(is_task_due_today(task_mon, date(2026, 8, 10)))
        self.assertFalse(is_task_due_today(task_tue, date(2026, 8, 10)))

    def test_monthly_task(self):
        task_10th = {"id": "t4", "period_type": "month", "date": "10", "time": "09:00"}
        task_15th = {"id": "t5", "period_type": "month", "date": "15", "time": "09:00"}
        self.assertTrue(is_task_due_today(task_10th, date(2026, 8, 10)))
        self.assertFalse(is_task_due_today(task_15th, date(2026, 8, 10)))

    def test_yearly_task(self):
        task_aug_10 = {"id": "t6", "period_type": "year", "date": "08-10", "time": "09:00"}
        task_aug_11 = {"id": "t7", "period_type": "year", "date": "08-11", "time": "09:00"}
        self.assertTrue(is_task_due_today(task_aug_10, date(2026, 8, 10)))
        self.assertFalse(is_task_due_today(task_aug_11, date(2026, 8, 10)))

if __name__ == "__main__":
    unittest.main()
