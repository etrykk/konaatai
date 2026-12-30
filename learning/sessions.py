# Author: Etrykk
# Date: 12/30/2026
# Purpose: Coordinate study attempts, review scheduling & database transactions

from database.repositories import (get_review_schedule, get_question_by_id,
                                   insert_attempt, upsert_review_schedule)
from learning.scheduler import (calculate_consecutive_correct,
                                calculate_review_interval,
                                calculate_next_due_date)

def _get_current_consecutive_correct(db_connection, question_id):
    review_sch = get_review_schedule(db_connection, question_id)
    if review_sch is None:
        return 0
    consecutive_correct = review_sch[3]
    return consecutive_correct

def _calculate_review_schedule(current_consecutive_correct, correctness,
                               current_date):
    consecutive_correct = calculate_consecutive_correct(current_consecutive_correct,
                                                              correctness)
    review_interval = calculate_review_interval(consecutive_correct)
    next_due_date = calculate_next_due_date(current_date, review_interval)
    return (next_due_date, review_interval, consecutive_correct)

def _validate_active_question(db_connection, question_id):
    question = get_question_by_id(db_connection, question_id)
    if question is None:
        raise ValueError("Question does not exist.")
    is_active = question[4]
    if is_active == 0:
        raise ValueError("Cannot record an attempt for an archived question.")
        
def record_attempt(db_connection,
                   question_id,
                   submitted_answer,
                   confidence_level,
                   correctness,
                   response_time,
                   current_date):
    if db_connection.in_transaction:
        raise RuntimeError("Cannot record an attempt during an active transaction.")
    sql = "BEGIN;"
    db_connection.execute(sql)
    try:
        _validate_active_question(db_connection, question_id)
        current_consecutive_correct = _get_current_consecutive_correct(db_connection,
                                                                       question_id)
        next_due_date, review_interval, consecutive_correct = _calculate_review_schedule(current_consecutive_correct, correctness, current_date)
        attempt_id = insert_attempt(db_connection, question_id, submitted_answer,
                                    confidence_level, correctness, response_time, next_due_date)
        review_schedule = upsert_review_schedule(db_connection, question_id,
                               next_due_date, review_interval, consecutive_correct)
        if not review_schedule:
            raise RuntimeError("Failed to save the review schedule.")
        db_connection.commit()
    except Exception:
        if db_connection.in_transaction:
            db_connection.rollback()
        raise
    return attempt_id

def _validate_session_size(session_size):
    if type(session_size) != int:
        raise TypeError("Session size must be an integer.")
    if session_size <= 0:
        raise ValueError("Session size must be greater than zero.")
        
def _validate_new_question_percentage(new_question_percentage):
    if type(new_question_percentage) != int:
        raise TypeError("New question percentage must be an integer.")
    if new_question_percentage < 0 or new_question_percentage > 100:
        raise ValueError("New question percentage must be between 0 and 100.")
        
def _calculate_question_distribution(session_size, new_question_percentage):
    _validate_session_size(session_size)
    _validate_new_question_percentage(new_question_percentage)
    new_question_count = (session_size * new_question_percentage) // 100
    due_question_count = session_size - new_question_count
    return (due_question_count, new_question_count)

def _adjust_question_distribution(session_size,
                                  new_question_percentage,
                                  available_due,
                                  available_new):
    (requested_due, requested_new) = _calculate_question_distribution(session_size, new_question_percentage)
    due_count = min(requested_due, available_due)
    new_count = min(requested_new, available_new)
    remaining_slots = session_size - due_count - new_count
    if remaining_slots > 0 and new_question_percentage < 100:
        unused_due = available_due - due_count
        extra_due = min(remaining_slots, unused_due)
        due_count += extra_due
        remaining_slots -= extra_due
    if remaining_slots > 0 and new_question_percentage > 0:
        unused_new = available_new - new_count
        extra_new = min(remaining_slots, unused_new)
        new_count += extra_new
    return (due_count, new_count)