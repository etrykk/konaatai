# Author: Etrykk
# Date: 12/30/2026
# Purpose: Test learning logic, review scheduling, scoring & study sessions

import pytest
from learning.scheduler import (calculate_consecutive_correct, calculate_review_interval,
                                calculate_next_due_date)

# All calculate consecutive correct tests

@pytest.mark.parametrize("current_consecutive_correct, expected_result", [
    (0, 1),
    (1, 2),
    (2, 3),
    (3, 4),
    (10, 11)
])
def test_calculate_consecutive_correct_answer(current_consecutive_correct,
                                              expected_result):
    consec_correct = calculate_consecutive_correct(current_consecutive_correct, 
                                                   correctness=1)
    assert consec_correct == expected_result
    
@pytest.mark.parametrize("current_consecutive_correct", [
    0,
    1,
    2,
    3,
    10
])
def test_calculate_consecutive_correct_incorrect_answer(current_consecutive_correct):
    consec_correct = calculate_consecutive_correct(current_consecutive_correct, 
                                                   correctness=0)
    assert consec_correct == 0

@pytest.mark.parametrize("current_consecutive_correct, correctness", [
    (-1, 0),
    (-1, 1),
    (-5, 0),
    (-5, 1)
])
def test_calculate_consecutive_correct_negative_count(current_consecutive_correct, 
                                                      correctness):
    with pytest.raises(ValueError, match="Current consecutive correct cannot be negative"):
        calculate_consecutive_correct(current_consecutive_correct, correctness)
        
@pytest.mark.parametrize("current_consecutive_correct", [
    "3",
    3.0,
    2.5,
    None,
    True,
    False,
    [],
    {}
])
def test_calculate_consecutive_correct_invalid_count_type(current_consecutive_correct):
    with pytest.raises(TypeError, match="Current consecutive correct must be an integer"):
        calculate_consecutive_correct(current_consecutive_correct, correctness=1)

@pytest.mark.parametrize("correctness", [
    "0",
    "1",
    0.0,
    1.0,
    0.5,
    None,
    True,
    False,
    [],
    {}
])
def test_calculate_consecutive_correct_invalid_correctness_type(correctness):
    with pytest.raises(TypeError, match="Correctness must be an integer"):
        calculate_consecutive_correct(current_consecutive_correct=3, 
                                      correctness=correctness)

@pytest.mark.parametrize("correctness", [
    -1,
    -5,
    2,
    5
])
def test_calculate_consecutive_correct_invalid_correctness_value(correctness):
    with pytest.raises(ValueError, match="Correctness must be 0 or 1"):
        calculate_consecutive_correct(current_consecutive_correct=3, 
                                      correctness=correctness)

# All calculate review interval tests

@pytest.mark.parametrize("consecutive_correct, expected_interval", [
    (0, 1),
    (1, 1),
    (2, 3),
    (3, 7)
])
def test_calculate_review_interval(consecutive_correct, expected_interval):
    review_interval = calculate_review_interval(consecutive_correct)
    assert review_interval == expected_interval
    
@pytest.mark.parametrize("consecutive_correct", [
    4,
    5,
    10,
    100
])
def test_calculate_review_interval_maximum_interval(consecutive_correct):
    review_interval = calculate_review_interval(consecutive_correct)
    assert review_interval == 7
    
@pytest.mark.parametrize("consecutive_correct", [
    -1,
    -5,
    -100
])
def test_calculate_review_interval_negative_count(consecutive_correct):
    with pytest.raises(ValueError, match="Consecutive correct cannot be negative"):
        calculate_review_interval(consecutive_correct)

@pytest.mark.parametrize("consecutive_correct", [
    "0",
    "1",
    0.0,
    1.0,
    0.5,
    None,
    True,
    False,
    [],
    {}
])
def test_calculate_review_interval_invalid_count_type(consecutive_correct):
    with pytest.raises(TypeError, match="Consecutive correct must be an integer"):
        calculate_review_interval(consecutive_correct)
        
# All calculate next due date tests

@pytest.mark.parametrize("current_date, review_interval, expected_date", [
    ("2026-01-01", 1, "2026-01-02"),
    ("2026-01-01", 3, "2026-01-04"),
    ("2026-01-01", 7, "2026-01-08"),
    ("2026-06-10", 5, "2026-06-15")
    ])
def test_calculate_next_due_date(current_date, review_interval, expected_date):
    ret_date = calculate_next_due_date(current_date, review_interval)
    assert ret_date == expected_date
    
@pytest.mark.parametrize("current_date, review_interval, expected_date", [
    ("2026-01-31", 1, "2026-02-01"),
    ("2026-04-30", 1, "2026-05-01"),
    ("2026-02-28", 1, "2026-03-01"),
    ("2026-06-28", 7, "2026-07-05")
    ])
def test_calculate_next_due_date_month_boundary(current_date, 
                                                review_interval,
                                                expected_date):
    ret_date = calculate_next_due_date(current_date, review_interval)
    assert ret_date == expected_date
    
@pytest.mark.parametrize("current_date, review_interval, expected_date", [
    ("2026-12-31", 1, "2027-01-01"),
    ("2026-12-30", 3, "2027-01-02"),
    ("2026-12-28", 7, "2027-01-04"),
    ])
def test_calculate_next_due_date_year_boundary(current_date, 
                                               review_interval,
                                               expected_date):
    ret_date = calculate_next_due_date(current_date, review_interval)
    assert ret_date == expected_date
    
@pytest.mark.parametrize("current_date, review_interval, expected_date", [
    ("2028-02-28", 1, "2028-02-29"),
    ("2028-02-29", 1, "2028-03-01"),
    ("2028-02-27", 3, "2028-03-01")
    ])
def test_calculate_next_due_date_leap_year(current_date, 
                                           review_interval,
                                           expected_date):
    ret_date = calculate_next_due_date(current_date, review_interval)
    assert ret_date == expected_date
    
@pytest.mark.parametrize("current_date", [
    20260101,
    2026.01,
    None,
    True,
    False,
    [],
    {}
    ])
def test_calculate_next_due_date_invalid_date_type(current_date):
    with pytest.raises(TypeError, match="Current date must be a string"):
        calculate_next_due_date(current_date, review_interval=3)
        
@pytest.mark.parametrize("current_date", [
    "2026-02-29",
    "2026-04-31",
    "2026-13-01",
    "2026-01-00"
    ])
def test_calculate_next_due_date_invalid_date(current_date):
    with pytest.raises(ValueError, match="Date is in an invalid format"):
        calculate_next_due_date(current_date, review_interval=3)

@pytest.mark.parametrize("current_date", [
    "",
    "not-a-date",
    "2026/01/15",
    "2026-1-15"
    ])
def test_calculate_next_due_date_malformed_date(current_date):
    with pytest.raises(ValueError, match="Date is in an invalid format"):
        calculate_next_due_date(current_date, review_interval=3)

@pytest.mark.parametrize("current_date", [
    "20260115",
    "2026-W03-4"
    ])
def test_calculate_next_due_date_invalid_format(current_date):
    with pytest.raises(ValueError, match="Dates must use the YYYY-MM-DD format"):
        calculate_next_due_date(current_date, review_interval=3)

@pytest.mark.parametrize("review_interval", [
    0,
    -1,
    -7
    ])
def test_calculate_next_due_date_invalid_interval(review_interval):
    with pytest.raises(ValueError, match="Review interval must be greater than zero"):
        calculate_next_due_date(current_date="2026-01-15",
                                review_interval=review_interval)

@pytest.mark.parametrize("review_interval", [
    "0",
    "1",
    0.0,
    1.0,
    0.5,
    None,
    True,
    False,
    [],
    {}
])
def test_calculate_next_due_date_invalid_interval_type(review_interval):
    with pytest.raises(TypeError, match="Review interval must be an integer"):
        calculate_next_due_date(current_date="2026-01-15",
                                review_interval=review_interval)