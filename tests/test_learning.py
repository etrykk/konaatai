# Author: Etrykk
# Date: 12/30/2026
# Purpose: Test learning logic, review scheduling, scoring & study sessions

import pytest
import sqlite3
from learning.scheduler import (calculate_consecutive_correct, calculate_review_interval,
                                calculate_next_due_date)
from learning.sessions import (_get_current_consecutive_correct,
                               _calculate_review_schedule,
                               _validate_active_question,
                               record_attempt, _validate_session_size,
                               _validate_new_question_percentage,
                               _calculate_question_distribution,
                               _adjust_question_distribution)
from database.connection import initialize_database
from database.repositories import (insert_topic, insert_question, upsert_review_schedule,
                                   deactivate_question, get_attempt_by_id,
                                   get_review_schedule, get_attempts_by_question,
                                   get_question_by_id)

@pytest.fixture()
def sample_question(temp_db):
    initialize_database(temp_db)
    topic_id = insert_topic(temp_db, name="miyuki")
    question_id = insert_question(temp_db, topic_id, prompt="Does Miyuki wear glasses",
                                  reference_answer="yes")
    return question_id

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
    
# All get current consecutive correct tests

def test_get_current_consecutive_correct_no_schedule(temp_db, sample_question):
    question_id = sample_question
    correct_ques_count = _get_current_consecutive_correct(temp_db, question_id)
    assert correct_ques_count == 0
    
@pytest.mark.parametrize("review_interval, consecutive_correct", [
    (1, 0),
    (3, 2),
    (7, 5)
])
def test_get_current_consecutive_correct_existing_schedule(temp_db,
                                                           review_interval,
                                                           consecutive_correct,
                                                           sample_question):
    question_id = sample_question
    upsert_review_schedule(temp_db, question_id, next_due_date="2026-01-08",
                           review_interval=review_interval,
                           consecutive_correct=consecutive_correct)
    correct_ques_count = _get_current_consecutive_correct(temp_db, question_id)
    assert correct_ques_count == consecutive_correct
    
# All calculate review schedule 

@pytest.mark.parametrize("current_consecutive_correct, expected_schedule", [
    (0, ("2026-01-02", 1, 1)),
    (1, ("2026-01-04", 3, 2)),
    (2, ("2026-01-08", 7, 3)),
    (3, ("2026-01-08", 7, 4)),
    (5, ("2026-01-08", 7, 6))
    ])
def test_calculate_review_schedule_correct_answer(current_consecutive_correct,
                                                  expected_schedule):
    schedule = _calculate_review_schedule(current_consecutive_correct, correctness=1,
                                          current_date="2026-01-01")
    assert schedule == expected_schedule

@pytest.mark.parametrize("current_consecutive_correct", [
    0,
    1,
    2,
    3,
    5
    ])
def test_calculate_review_schedule_incorrect_answer(current_consecutive_correct):
    schedule = _calculate_review_schedule(current_consecutive_correct, correctness=0,
                                          current_date="2026-01-01")
    expected_schedule =  ("2026-01-02", 1, 0)
    assert schedule == expected_schedule

@pytest.mark.parametrize("current_consecutive_correct, correctness, current_date, expected_schedule", [
    (1, 1, "2026-12-30", ("2027-01-02", 3, 2)),
    (2, 1, "2028-02-23", ("2028-03-01", 7, 3)),
    (5, 0, "2026-04-30", ("2026-05-01", 1, 0))
    ])
def test_calculate_review_schedule_date_boundaries(current_consecutive_correct,
                                                   correctness,
                                                   current_date,
                                                   expected_schedule
                                                   ):
    schedule = _calculate_review_schedule(current_consecutive_correct, correctness,
                                          current_date)
    assert schedule == expected_schedule

@pytest.mark.parametrize("current_consecutive_correct, correctness, current_date, expected_message", [
    (-1, 1, "2026-01-01", "Current consecutive correct cannot be negative"),
    (1, 2, "2026-01-01", "Correctness must be 0 or 1"),
    (1, 1, "2026-02-29", "Date is in an invalid format")
    ])
def test_calculate_review_schedule_invalid_values(current_consecutive_correct,
                                                   correctness,
                                                   current_date,
                                                   expected_message):
    with pytest.raises(ValueError, match=expected_message):
        _calculate_review_schedule(current_consecutive_correct, correctness,
                                   current_date)

@pytest.mark.parametrize("current_consecutive_correct, correctness, current_date, expected_message", [
    ("1", 1, "2026-01-01", "Current consecutive correct must be an integer"),
    (1, True, "2026-01-01", "Correctness must be an integer"),
    (1, 1, None, "Current date must be a string")
    ])
def test_calculate_review_schedule_invalid_types(current_consecutive_correct,
                                                 correctness,
                                                 current_date,
                                                 expected_message):
    with pytest.raises(TypeError, match=expected_message):
        _calculate_review_schedule(current_consecutive_correct, correctness,
                                   current_date)

# All validate active question tests

def test_validate_active_question_active(temp_db, sample_question):
    question_id = sample_question
    is_active = _validate_active_question(temp_db, question_id)
    assert is_active is None
    
def test_validate_active_question_archived(temp_db, sample_question):
    question_id = sample_question
    deactivate_question(temp_db, question_id)
    with pytest.raises(ValueError, match="Cannot record an attempt for an archived question"):
        _validate_active_question(temp_db, question_id)
        
def test_validate_active_question_nonexistent(temp_db):
    initialize_database(temp_db)
    question_id = 999
    with pytest.raises(ValueError, match="Question does not exist"):
        _validate_active_question(temp_db, question_id)

# All record attempt tests

def test_record_attempt_first_correct_answer(temp_db, sample_question):
    question_id = sample_question
    temp_db.commit()
    attempt_id = record_attempt(temp_db, question_id, submitted_answer="yes",
                               confidence_level=85, correctness=1, response_time=4.5,
                               current_date="2026-01-01")
    attempt = get_attempt_by_id(temp_db, attempt_id)
    review_schedule = get_review_schedule(temp_db, question_id)
    expected_attempt = (question_id, "yes", 85, 1, 4.5, "2026-01-02", attempt_id)
    expected_schedule = (question_id, "2026-01-02", 1, 1)
    assert attempt_id > 0 
    assert attempt[:7] == expected_attempt
    assert review_schedule == expected_schedule
    assert not temp_db.in_transaction
    
def test_record_attempt_consecutive_correct_answers(temp_db, sample_question):
    question_id = sample_question
    temp_db.commit()
    first_attempt_id = record_attempt(temp_db, question_id, submitted_answer="yes",
                               confidence_level=85, correctness=1, response_time=4.5,
                               current_date="2026-01-01")
    second_attempt_id = record_attempt(temp_db, question_id, submitted_answer="yes",
                               confidence_level=90, correctness=1, response_time=3.0,
                               current_date="2026-01-02")
    first_attempt = get_attempt_by_id(temp_db, first_attempt_id)
    second_attempt = get_attempt_by_id(temp_db, second_attempt_id)
    review_schedule = get_review_schedule(temp_db, question_id)
    expected_schedule = (question_id, "2026-01-05", 3, 2)
    assert first_attempt_id != second_attempt_id 
    assert first_attempt[5] == "2026-01-02"
    assert second_attempt[5] == "2026-01-05"
    assert review_schedule == expected_schedule
    assert not temp_db.in_transaction

def test_record_attempt_incorrect_answer_resets_schedule(temp_db, sample_question):
    question_id = sample_question
    upsert_review_schedule(temp_db, question_id, next_due_date="2026-01-05", 
                           review_interval=3, consecutive_correct=2)
    temp_db.commit()
    attempt_id = record_attempt(temp_db, question_id, submitted_answer="no",
                                confidence_level=80, correctness=0, response_time=4.0,
                                current_date="2026-01-05")
    attempt = get_attempt_by_id(temp_db, attempt_id)
    review_schedule = get_review_schedule(temp_db, question_id)
    expected_attempt = (question_id, "no", 80, 0, 4.0, "2026-01-06", attempt_id)
    expected_schedule = (question_id, "2026-01-06", 1, 0)
    assert attempt[:7] == expected_attempt
    assert review_schedule == expected_schedule
    assert not temp_db.in_transaction

def test_record_attempt_archived_question(temp_db, sample_question):
    question_id = sample_question
    deactivate_question(temp_db, question_id)
    temp_db.commit()
    with pytest.raises(ValueError, match="Cannot record an attempt for an archived question"):
        record_attempt(temp_db, question_id, submitted_answer="yes",
                       confidence_level=85, correctness=1, response_time=4.5,
                       current_date="2026-01-01")
    attempts = get_attempts_by_question(temp_db, question_id)
    review_schedule = get_review_schedule(temp_db, question_id)
    assert attempts == []
    assert review_schedule is None
    assert not temp_db.in_transaction

def test_record_attempt_nonexistent_question(temp_db):
    initialize_database(temp_db)
    question_id = 999
    with pytest.raises(ValueError, match="Question does not exist"):
        record_attempt(temp_db, question_id, submitted_answer="yes",
                       confidence_level=85, correctness=1, response_time=4.5,
                       current_date="2026-01-01")
    attempts = get_attempts_by_question(temp_db, question_id)
    review_schedule = get_review_schedule(temp_db, question_id)
    assert attempts == []
    assert review_schedule is None
    assert not temp_db.in_transaction

def test_record_attempt_active_transaction(temp_db, sample_question):
    question_id = sample_question
    assert temp_db.in_transaction
    with pytest.raises(RuntimeError, match="Cannot record an attempt during an active transaction"):
        record_attempt(temp_db, question_id, submitted_answer="yes",
                       confidence_level=85, correctness=1, response_time=4.5,
                       current_date="2026-01-01")
    assert temp_db.in_transaction
    question = get_question_by_id(temp_db, question_id)
    assert question is not None
    attempts = get_attempts_by_question(temp_db, question_id)
    review_schedule = get_review_schedule(temp_db, question_id)
    assert attempts == []
    assert review_schedule is None
    temp_db.rollback()
    question = get_question_by_id(temp_db, question_id)
    assert question is None

def test_record_attempt_rolls_back_on_schedule_failure(temp_db, sample_question,
                                                       monkeypatch):
    question_id = sample_question
    upsert_review_schedule(temp_db, question_id, next_due_date="2026-01-05",
                           review_interval=3, consecutive_correct=2)
    temp_db.commit()
    def failed_upsert(*args, **kwargs):
        return False
    monkeypatch.setattr("learning.sessions.upsert_review_schedule", failed_upsert)
    with pytest.raises(RuntimeError, match="Failed to save the review schedule"):
        record_attempt(temp_db, question_id, submitted_answer="yes",
                       confidence_level=85, correctness=1, response_time=4.5,
                       current_date="2026-01-01")
    attempts = get_attempts_by_question(temp_db, question_id)
    review_schedule = get_review_schedule(temp_db, question_id)
    expected_schedule =  (question_id, "2026-01-05", 3, 2)
    assert attempts == []
    assert review_schedule == expected_schedule
    assert not temp_db.in_transaction
    
def test_record_attempt_rolls_back_on_insert_failure(temp_db, sample_question,):
    question_id = sample_question
    temp_db.commit()
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed: confidence_level BETWEEN 0 AND 100"):
        record_attempt(temp_db, question_id, submitted_answer="yes",
                       confidence_level=101, correctness=1, response_time=4.5,
                       current_date="2026-01-01")
    attempts = get_attempts_by_question(temp_db, question_id)
    review_schedule = get_review_schedule(temp_db, question_id)
    assert attempts == []
    assert review_schedule is None
    assert not temp_db.in_transaction

def test_record_attempt_rolls_back_after_schedule_update(temp_db, sample_question,
                                                       monkeypatch):
    question_id = sample_question
    upsert_review_schedule(temp_db, question_id, next_due_date="2026-01-05",
                           review_interval=3, consecutive_correct=2)
    temp_db.commit()
    def failed_schedule_update(*args, **kwargs):
        upsert_review_schedule(*args, **kwargs)
        raise sqlite3.OperationalError("Simulated schedule error")
    monkeypatch.setattr("learning.sessions.upsert_review_schedule", failed_schedule_update)
    with pytest.raises(sqlite3.OperationalError, match="Simulated schedule error"):
        record_attempt(temp_db, question_id, submitted_answer="yes",
                       confidence_level=85, correctness=1, response_time=4.5,
                       current_date="2026-01-05")
    attempts = get_attempts_by_question(temp_db, question_id)
    review_schedule = get_review_schedule(temp_db, question_id)
    expected_schedule =  (question_id, "2026-01-05", 3, 2)
    assert attempts == []
    assert review_schedule == expected_schedule
    assert not temp_db.in_transaction

def test_record_attempt_succeeds_after_rollback(temp_db, sample_question):
    question_id = sample_question
    temp_db.commit()
    with pytest.raises(sqlite3.IntegrityError):
        record_attempt(temp_db, question_id, submitted_answer="yes",
                       confidence_level=101, correctness=1, response_time=4.5,
                       current_date="2026-01-01")
    assert not temp_db.in_transaction
    attempt_id = record_attempt(temp_db, question_id, submitted_answer="yes",
                                confidence_level=85, correctness=1, response_time=4.5,
                                current_date="2026-01-01")
    attempts = get_attempts_by_question(temp_db, question_id)
    review_schedule = get_review_schedule(temp_db, question_id)
    expected_schedule = (question_id, "2026-01-02", 1, 1)
    assert attempt_id > 0
    assert len(attempts) == 1
    assert review_schedule == expected_schedule
    assert not temp_db.in_transaction

def test_record_attempt_first_incorrect_answer(temp_db, sample_question):
    question_id = sample_question
    temp_db.commit()
    attempt_id = record_attempt(temp_db, question_id, submitted_answer="no",
                                confidence_level=40, correctness=0, response_time=6.5,
                                current_date="2026-01-01")
    attempt = get_attempt_by_id(temp_db, attempt_id)
    review_schedule = get_review_schedule(temp_db, question_id)
    expected_attempt = (question_id, "no", 40, 0, 6.5, "2026-01-02", attempt_id)
    expected_schedule =  (question_id, "2026-01-02", 1, 0)
    assert attempt_id > 0
    assert attempt[:7] == expected_attempt
    assert review_schedule == expected_schedule
    assert not temp_db.in_transaction

# All validate session size tests

@pytest.mark.parametrize("session_size", [
    1,
    5,
    10,
    20,
    50,
    100
    ])
def test_validate_session_size_valid(session_size):
    validated_session = _validate_session_size(session_size)
    assert validated_session is None
    
@pytest.mark.parametrize("session_size", [
    0,
    -1,
    -5
    ])
def test_validate_session_size_invalid_value(session_size):
    with pytest.raises(ValueError, match="Session size must be greater than zero"):
        _validate_session_size(session_size)
        
@pytest.mark.parametrize("session_size", [
    "10",
    10.0,
    2.5,
    None,
    True,
    False,
    [],
    {}
    ])
def test_validate_session_size_invalid_type(session_size):
    with pytest.raises(TypeError, match="Session size must be an integer"):
        _validate_session_size(session_size)
        
# All validate new question percentage tests

@pytest.mark.parametrize("new_question_percentage", [
    0,
    1,
    5,
    20,
    50,
    99,
    100
    ])
def test_validate_new_question_percentage_valid(new_question_percentage):
    validated_question_percentage = _validate_new_question_percentage(new_question_percentage)
    assert validated_question_percentage is None

@pytest.mark.parametrize("new_question_percentage", [
    -1,
    -20,
    101,
    120
    ])
def test_validate_new_question_percentage_invalid_value(new_question_percentage):
    with pytest.raises(ValueError, match="New question percentage must be between 0 and 100"):
        _validate_new_question_percentage(new_question_percentage)
        
@pytest.mark.parametrize("new_question_percentage", [
    "10",
    10.0,
    2.5,
    None,
    True,
    False,
    [],
    {}
    ])
def test_validate_new_question_percentage_invalid_type(new_question_percentage):
    with pytest.raises(TypeError, match="New question percentage must be an integer"):
        _validate_new_question_percentage(new_question_percentage)


# All calculate question distribution tests

@pytest.mark.parametrize("session_size, new_question_percentage, expected_distribution", [
    (20, 20, (16, 4)),
    (10, 50, (5, 5)),
    (15, 20, (12, 3)),
    (40, 25, (30, 10)),
    (100, 75, (25, 75))
    ])
def test_calculate_question_distribution_valid(session_size, new_question_percentage,
                                               expected_distribution):
    question_distribution = _calculate_question_distribution(session_size, 
                                                             new_question_percentage)
    assert question_distribution == expected_distribution
    
@pytest.mark.parametrize("session_size, new_question_percentage, expected_distribution", [
    (1, 0, (1, 0)),
    (1, 100, (0, 1)),
    (10, 0, (10, 0)),
    (10, 100, (0, 10))
    ])
def test_calculate_question_distribution_percentage_boundaries(session_size, 
                                                               new_question_percentage,
                                                               expected_distribution):
    question_distribution = _calculate_question_distribution(session_size, 
                                                             new_question_percentage)
    assert question_distribution == expected_distribution
    
@pytest.mark.parametrize("session_size, new_question_percentage, expected_distribution", [
    (3, 20, (3, 0)),
    (7, 20, (6, 1)),
    (5, 50, (3, 2)),
    (10, 99, (1, 9))
    ])
def test_calculate_question_distribution_rounding(session_size, 
                                                  new_question_percentage,
                                                  expected_distribution):
    question_distribution = _calculate_question_distribution(session_size, 
                                                             new_question_percentage)
    assert question_distribution == expected_distribution
    
@pytest.mark.parametrize("session_size, new_question_percentage, expected_message", [
    (0, 20, "Session size must be greater than zero"),
    (-1, 20, "Session size must be greater than zero"),
    (10, -1, "New question percentage must be between 0 and 100"),
    (10, 101, "New question percentage must be between 0 and 100")
    ])
def test_calculate_question_distribution_invalid_values(session_size, 
                                                        new_question_percentage,
                                                        expected_message):
    with pytest.raises(ValueError, match=expected_message):
        _calculate_question_distribution(session_size, new_question_percentage)

@pytest.mark.parametrize("session_size, new_question_percentage, expected_message", [
    ("10", 20, "Session size must be an integer"),
    (True, 20, "Session size must be an integer"),
    (10, 20.0, "New question percentage must be an integer"),
    (10, False, "New question percentage must be an integer")
    ])
def test_calculate_question_distribution_invalid_types(session_size, 
                                                        new_question_percentage,
                                                        expected_message):
    with pytest.raises(TypeError, match=expected_message):
        _calculate_question_distribution(session_size, new_question_percentage)

# All adjust question distribution tests

@pytest.mark.parametrize("session_size, new_question_percentage, available_due, available_new, expected_distribution", [
    (20, 20, 30, 10, (16, 4)),
    (20, 20, 16, 4, (16, 4)),
    (10, 50, 8, 9, (5, 5)),
    (7, 20, 8, 5, (6, 1))
    ])
def test_adjust_question_distribution_sufficient_questions(session_size, 
                                                           new_question_percentage,
                                                           available_due,
                                                           available_new,
                                                           expected_distribution):
    question_distribution = _adjust_question_distribution(session_size, new_question_percentage, 
                                                          available_due, available_new)
    assert question_distribution == expected_distribution
    
    