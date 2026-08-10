import logging
from datetime import datetime, date
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

def is_task_due_today(task: Dict[str, Any], current_date: date) -> bool:
    """
    Check if a task is scheduled for the given date according to its period_type and date spec.
    
    period_type:
      - 'day': date can be "*" or ignored
      - 'week': date specifies day of week (1=Monday, ..., 7=Sunday or 0=Monday..6=Sunday)
                Let's support ISO weekday (1=Monday, 7=Sunday) or integer strings.
      - 'month': date specifies day of month (e.g., "1" for 1st of month)
      - 'year': date specifies MM-DD (e.g. "08-10")
    """
    period_type = str(task.get("period_type", "")).lower()
    task_date = str(task.get("date", "")).strip()

    if period_type == "day":
        return True
    
    if period_type == "week":
        # current_date.isoweekday(): Mon=1, Sun=7
        try:
            target_weekday = int(task_date)
            return current_date.isoweekday() == target_weekday
        except ValueError:
            logger.error(f"Invalid week date '{task_date}' for task {task.get('id')}")
            return False
            
    if period_type == "month":
        try:
            target_day = int(task_date)
            return current_date.day == target_day
        except ValueError:
            logger.error(f"Invalid month date '{task_date}' for task {task.get('id')}")
            return False

    if period_type == "year":
        try:
            # task_date format: MM-DD
            target_month, target_day = map(int, task_date.split("-"))
            return current_date.month == target_month and current_date.day == target_day
        except ValueError:
            logger.error(f"Invalid year date '{task_date}' for task {task.get('id')}")
            return False

    return False


def get_task_trigger_datetime(task: Dict[str, Any], current_date: date) -> datetime:
    """Returns datetime object for when task is scheduled today."""
    time_str = str(task.get("time", "09:00")).strip()
    try:
        hour, minute = map(int, time_str.split(":"))
    except ValueError:
        hour, minute = 9, 0
    return datetime(current_date.year, current_date.month, current_date.day, hour, minute)
