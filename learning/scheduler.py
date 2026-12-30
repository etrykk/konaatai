# Author: Etrykk
# Date: 12/30/2026
# Purpose: Calculate review intervals, consecutive correct answers & next review dates

from config import DEFAULT_REVIEW_INTERVALS
from datetime import date, timedelta

def _validate_date(date_string):
    try:
        parsed_date = date.fromisoformat(date_string)
    except ValueError:
        raise ValueError("Date is in an invalid format.")
    if parsed_date.isoformat() != date_string:
        raise ValueError("Dates must use the YYYY-MM-DD format.")
    return parsed_date

def calculate_consecutive_correct(current_consecutive_correct, correctness):
    if type(current_consecutive_correct) != int:
        raise TypeError("Current consecutive correct must be an integer.")
    if current_consecutive_correct < 0:
        raise ValueError("Current consecutive correct cannot be negative.")
    if type(correctness) != int:
        raise TypeError("Correctness must be an integer.")
    if correctness != 0 and correctness != 1:
        raise ValueError("Correctness must be 0 or 1.")
    if correctness == 1:
        return current_consecutive_correct + 1
    return 0

def calculate_review_interval(consecutive_correct):
    if type(consecutive_correct) != int:
        raise TypeError("Consecutive correct must be an integer.")
    if consecutive_correct < 0:
        raise ValueError("Consecutive correct cannot be negative.")
    interval_index = consecutive_correct - 1
    interval_index = max(interval_index, 0)
    max_index = len(DEFAULT_REVIEW_INTERVALS) - 1
    interval_index = min(interval_index, max_index)
    return DEFAULT_REVIEW_INTERVALS[interval_index]

def calculate_next_due_date(current_date, review_interval):
    if type(current_date) != str:
        raise TypeError("Current date must be a string.")
    if type(review_interval) != int:
        raise TypeError("Review interval must be an integer.")
    if review_interval <= 0:
        raise ValueError("Review interval must be greater than zero.")
    parsed_date = _validate_date(current_date)
    review_duration = timedelta(days=review_interval)
    next_due_date = parsed_date + review_duration
    return next_due_date.isoformat()