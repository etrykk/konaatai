# Author: Etrykk
# Date: 12/27/2026
# Purpose: Load SQL queries & manage database operations

from config import QUERIES_PATH, CONFIDENCE_THRESHOLD, MEDIUM_CONFIDENCE_THRESHOLD
from functools import lru_cache
from datetime import date

def _store_query(all_queries, current_query, current_sql_lines):
    sql = "\n".join(current_sql_lines).strip()
    if not sql:
        raise ValueError(f"{current_query} query has no SQL statement.")
    all_queries[current_query] = sql

def _validate_date(date_string):
    try:
        parsed_date = date.fromisoformat(date_string)
    except ValueError:
        raise ValueError("Date is in an invalid format.")
    if parsed_date.isoformat() != date_string:
        raise ValueError("Dates must use the YYYY-MM-DD format.")
    return parsed_date

def _validate_date_range(start_date, end_date):
    parsed_start = _validate_date(start_date)
    parsed_end = _validate_date(end_date)
    if parsed_start > parsed_end:
        raise ValueError("Start date cannot be later than the end date.")

@lru_cache(maxsize=1)
def load_queries():
    query_info = QUERIES_PATH.read_text(encoding="utf-8")
    all_queries = {}
    current_query = None
    current_sql_lines = []
    
    for line in query_info.splitlines():
        if line.startswith("-- name:"):
            if current_query is not None:
                _store_query(all_queries, current_query, current_sql_lines)
            current_query = line.removeprefix("-- name:").strip()
            if current_query in all_queries:
                raise ValueError(f"Duplicate query name: {current_query}.")
            current_sql_lines.clear()
            if not current_query:
                raise ValueError("Query name cannot be empty.")
        elif current_query is not None and not line.strip().startswith("--"):
            current_sql_lines.append(line)
    if current_query is not None:
        _store_query(all_queries, current_query, current_sql_lines)
    return all_queries        
            
def get_query(query_name):
    all_queries = load_queries()
    if query_name not in all_queries:
        raise KeyError(f"Query '{query_name}' does not exist.")
    return all_queries[query_name]

# Topics

def insert_topic(db_connection, name):
    sql = get_query("insert_topic")
    topic_check = {"name": name}
    cursor = db_connection.execute(sql, topic_check)
    return cursor.lastrowid

def get_all_topics(db_connection):
    sql = get_query("get_all_topics")
    cursor = db_connection.execute(sql)
    return cursor.fetchall()
    
def get_topic_by_id(db_connection, topic_id):
    sql = get_query("get_topic_by_id")
    topic_id_check = {"topic_id": topic_id}
    cursor = db_connection.execute(sql, topic_id_check)
    return cursor.fetchone()

def get_topic_by_name(db_connection, name):
    sql = get_query("get_topic_by_name")
    topic_name_check = {"name": name}
    cursor = db_connection.execute(sql, topic_name_check)
    return cursor.fetchone()

def update_topic(db_connection, topic_id, name):
    sql = get_query("update_topic")
    update_check = {"name": name, "topic_id": topic_id}
    cursor = db_connection.execute(sql, update_check)
    return cursor.rowcount > 0

def delete_topic(db_connection, topic_id):
    sql = get_query("delete_topic")
    parameters = {"topic_id": topic_id}
    cursor = db_connection.execute(sql, parameters)
    return cursor.rowcount > 0

# Questions

def insert_question(db_connection, topic_id, prompt, reference_answer):
    sql = get_query("insert_question")
    parameters = {"topic_id": topic_id, "prompt": prompt, "reference_answer": reference_answer}
    cursor = db_connection.execute(sql, parameters)
    return cursor.lastrowid

def get_questions_by_topic(db_connection, topic_id):
    sql = get_query("get_questions_by_topic")
    parameters = {"topic_id": topic_id}
    cursor = db_connection.execute(sql, parameters)
    return cursor.fetchall()

def get_question_by_id(db_connection, question_id):
    sql = get_query("get_question_by_id")
    parameters = {"question_id": question_id}
    cursor = db_connection.execute(sql, parameters)
    return cursor.fetchone()

def update_question(db_connection, question_id, topic_id, prompt, reference_answer):
    sql = get_query("update_question")
    parameters = {"question_id": question_id, 
                  "topic_id": topic_id, "prompt": prompt, 
                  "reference_answer": reference_answer}
    cursor = db_connection.execute(sql, parameters)
    return cursor.rowcount > 0

def deactivate_question(db_connection, question_id):
    sql = get_query("deactivate_question")
    parameters = {"question_id": question_id}
    cursor = db_connection.execute(sql, parameters)
    return cursor.rowcount > 0

def reactivate_question(db_connection, question_id):
    sql = get_query("reactivate_question")
    parameters = {"question_id": question_id}
    cursor = db_connection.execute(sql, parameters)
    return cursor.rowcount > 0

def get_archived_questions(db_connection):
    sql = get_query("get_archived_questions")
    cursor = db_connection.execute(sql)
    return cursor.fetchall()

# Attempts

def insert_attempt(db_connection, question_id, submitted_answer, confidence_level, 
                   correctness, response_time, next_due_date):
    sql = get_query("insert_attempt")
    parameters = {"question_id": question_id,
                  "submitted_answer": submitted_answer,
                  "confidence_level": confidence_level,
                  "correctness": correctness,
                  "response_time": response_time,
                  "next_due_date": next_due_date}
    cursor = db_connection.execute(sql, parameters)
    return cursor.lastrowid

def get_attempt_by_id(db_connection, attempt_id):
    sql = get_query("get_attempt_by_id")
    parameters = {"attempt_id": attempt_id}
    cursor = db_connection.execute(sql, parameters)
    return cursor.fetchone()

def get_attempts_by_question(db_connection, question_id):
    sql = get_query("get_attempts_by_question")
    parameters = {"question_id": question_id}
    cursor = db_connection.execute(sql, parameters)
    return cursor.fetchall()

def get_recent_attempts(db_connection, limit=10):
    if limit < 0:
        raise ValueError("Recent attempt limit should not be less than 0.")
    sql = get_query("get_recent_attempts")
    parameters = {"limit": limit}
    cursor = db_connection.execute(sql, parameters)
    return cursor.fetchall()

def get_attempts_by_date_range(db_connection, start_date, end_date):
    _validate_date_range(start_date, end_date)
    sql = get_query("get_attempts_by_date_range")
    parameters = {"start_date": start_date,
                  "end_date": end_date}
    cursor = db_connection.execute(sql, parameters)
    return cursor.fetchall()

# Review Schedules

def upsert_review_schedule(db_connection, question_id, next_due_date,
                           review_interval, consecutive_correct):
    sql = get_query("upsert_review_schedule")
    parameters = {"question_id": question_id,
                  "next_due_date": next_due_date,
                  "review_interval": review_interval,
                  "consecutive_correct": consecutive_correct}
    cursor = db_connection.execute(sql, parameters)
    return cursor.rowcount > 0

def get_review_schedule(db_connection, question_id):
    sql = get_query("get_review_schedule")
    parameters = {"question_id": question_id}
    cursor = db_connection.execute(sql, parameters)
    return cursor.fetchone()

def get_due_questions(db_connection, current_date):
    _validate_date(current_date)
    sql = get_query("get_due_questions")
    parameters = {"current_date": current_date}
    cursor = db_connection.execute(sql, parameters)
    return cursor.fetchall()

def get_new_questions(db_connection):
    sql = get_query("get_new_questions")
    cursor = db_connection.execute(sql)
    return cursor.fetchall()

def get_due_question_count(db_connection, current_date):
    _validate_date(current_date)
    sql = get_query("get_due_question_count")
    parameters = {"current_date": current_date}
    cursor = db_connection.execute(sql, parameters)
    row = cursor.fetchone()
    return row[0]

def get_new_question_count(db_connection):
    sql = get_query("get_new_question_count")
    cursor = db_connection.execute(sql)
    row = cursor.fetchone()
    return row[0]

# Analytics

def get_overall_performance(db_connection):
    sql = get_query("get_overall_performance")
    cursor = db_connection.execute(sql)
    row = cursor.fetchone()
    return row

def get_topic_performance(db_connection):
    sql = get_query("get_topic_performance")
    cursor = db_connection.execute(sql)
    return cursor.fetchall()

def get_question_performance(db_connection, min_attempts=3):
    if min_attempts < 1:
        raise ValueError("At least one attempt is required.")
    sql = get_query("get_question_performance")
    parameters = {"min_attempts": min_attempts}
    cursor = db_connection.execute(sql, parameters)
    return cursor.fetchall()

def get_high_confidence_mistakes(db_connection,
                                 confidence_threshold=CONFIDENCE_THRESHOLD):
    if not 0 <= confidence_threshold <= 100:
        raise ValueError("Confidence threshold must be between 0 and 100.")
    sql = get_query("get_high_confidence_mistakes")
    parameters = {"confidence_threshold": confidence_threshold}
    cursor = db_connection.execute(sql, parameters)
    return cursor.fetchall()

def get_confidence_accuracy(db_connection,
                            high_confidence_threshold=CONFIDENCE_THRESHOLD,
                            medium_confidence_threshold=MEDIUM_CONFIDENCE_THRESHOLD):
    if not 0 <= high_confidence_threshold <= 100:
        raise ValueError("High confidence threshold must be between 0 and 100.")
    if not 0 <= medium_confidence_threshold <= 100:
        raise ValueError("Medium confidence threshold must be between 0 and 100.")
    if medium_confidence_threshold >= high_confidence_threshold:
        raise ValueError("Medium confidence threshold must be lower than the high confidence threshold.")
    sql = get_query("get_confidence_accuracy")
    parameters = {
        "high_threshold": high_confidence_threshold,
        "medium_threshold": medium_confidence_threshold
    }
    cursor = db_connection.execute(sql, parameters)
    return cursor.fetchall()

def get_daily_performance(db_connection, start_date, end_date):
    _validate_date_range(start_date, end_date)
    sql = get_query("get_daily_performance")
    parameters = {"start_date": start_date,
                  "end_date": end_date}
    cursor = db_connection.execute(sql, parameters)
    return cursor.fetchall()

def get_topic_progress(db_connection):
    sql = get_query("get_topic_progress")
    cursor = db_connection.execute(sql)
    return cursor.fetchall()

def get_performance_trends(db_connection,
                           previous_start_date,
                           previous_end_date,
                           current_start_date,
                           current_end_date
                           ):
    _validate_date_range(previous_start_date, previous_end_date)
    _validate_date_range(current_start_date, current_end_date)
    if previous_end_date >= current_start_date:
        raise ValueError("Previous period must end before the current period begins.")
    sql = get_query("get_performance_trends")
    parameters = {
        "previous_start_date": previous_start_date,
        "previous_end_date": previous_end_date,
        "current_start_date": current_start_date,
        "current_end_date": current_end_date
    }
    cursor = db_connection.execute(sql, parameters)
    return cursor.fetchone()
