# Author: Etrykk
# Date: 12/27/2026
# Purpose: Test SQL query loading, validation, caching & repository operations

import pytest
import database.repositories
import sqlite3
from database.repositories import (load_queries, get_query, insert_topic,
                                  get_all_topics, get_topic_by_id, get_topic_by_name,
                                  update_topic, delete_topic, insert_question,
                                  get_questions_by_topic, get_question_by_id,
                                  update_question, deactivate_question,
                                  reactivate_question, get_archived_questions,
                                  insert_attempt, get_attempt_by_id,
                                  get_attempts_by_question, get_recent_attempts,
                                  get_attempts_by_date_range, upsert_review_schedule,
                                  get_review_schedule, get_due_questions,
                                  get_new_questions, get_due_question_count,
                                  get_new_question_count, get_overall_performance,
                                  get_topic_performance, get_question_performance,
                                  get_high_confidence_mistakes, get_confidence_accuracy,
                                  get_daily_performance, get_topic_progress,
                                  get_performance_trends)
from textwrap import dedent
from datetime import datetime, timezone
from database.connection import initialize_database

# Edit: all topic variable names are randomly chosen from the show lucky star
# and don't have any meaning outside of that. Through the testing,
# variable names were changed a few times but I don't feel like fixing it.
# They mostly stay consistent through each set of tests, but I am so tired
# of writing tests :,)
# Ex topic_id: hiyori_id = insert_topic(temp_db, "hiyori")
# Ex question_id: question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")


@pytest.fixture(autouse=True)
def clear_query_cache():
    load_queries.cache_clear()
    yield
    load_queries.cache_clear()
    
# All load queries tests

def test_load_queries(tmp_path, monkeypatch):
    temp_file = tmp_path / "queries.sql"
    monkeypatch.setattr(database.repositories, "QUERIES_PATH", temp_file)
    
    query = """
    -- name: first_query
    SELECT 1;
    
    -- name: second_query
    SELECT 2;
    """
    temp_file.write_text(dedent(query), encoding="utf-8")    
    expected_query = {
        "first_query": "SELECT 1;",
        "second_query": "SELECT 2;"
        }
    actual_queries = load_queries()
    assert expected_query == actual_queries
    
def test_load_queries_ignores_comments(tmp_path, monkeypatch):
    temp_file = tmp_path / "queries.sql"
    monkeypatch.setattr(database.repositories, "QUERIES_PATH", temp_file)

    query = """
    /*
    Author: Etrykk
    Purpose: Test query loading
    */
    
    -- Topics
    
    -- name: first_query
    SELECT 1;
    
    -- Questions
    
    -- name: second_query
    SELECT 2;
    """
    temp_file.write_text(dedent(query), encoding="utf-8")    
    expected_query = {
        "first_query": "SELECT 1;",
        "second_query": "SELECT 2;"
        }
    actual_queries = load_queries()
    assert expected_query == actual_queries

def test_load_queries_duplicate_names(tmp_path, monkeypatch):
    temp_file = tmp_path / "queries.sql"
    monkeypatch.setattr(database.repositories, "QUERIES_PATH", temp_file)

    query = """
    -- name: example_query
    SELECT 1;
    
    -- name: example_query
    SELECT 2;
    """
    temp_file.write_text(dedent(query), encoding="utf-8")    
    with pytest.raises(ValueError, match="Duplicate query name"):
        load_queries()

def test_load_queries_empty_name(tmp_path, monkeypatch):
    temp_file = tmp_path / "queries.sql"
    monkeypatch.setattr(database.repositories, "QUERIES_PATH", temp_file)

    query = """
    -- name:
    SELECT 1;
    """
    temp_file.write_text(dedent(query), encoding="utf-8")    
    with pytest.raises(ValueError, match="Query name cannot be empty"):
        load_queries()

@pytest.mark.parametrize("query", [
    """
    -- name: empty_query

    -- name: valid_query
    SELECT 1;
    """,
    """
    -- name: valid_query
    SELECT 1;

    -- name: empty_query
    """
])
def test_load_queries_empty_sql(tmp_path, monkeypatch, query):
    temp_file = tmp_path / "queries.sql"
    monkeypatch.setattr(database.repositories, "QUERIES_PATH", temp_file)
    temp_file.write_text(dedent(query), encoding="utf-8")    
    with pytest.raises(ValueError, match="empty_query query has no SQL statement"):
        load_queries()

# All get queries tests

def test_get_query(tmp_path, monkeypatch):
    temp_file = tmp_path / "queries.sql"
    monkeypatch.setattr(database.repositories, "QUERIES_PATH", temp_file)
    query = """
    -- name: first_query
    SELECT 1;
    
    -- name: second_query
    SELECT 2;
    """
    temp_file.write_text(dedent(query), encoding="utf-8")    
    expected_query = "SELECT 2;"
    actual_query = get_query("second_query")
    assert expected_query == actual_query
    
def test_get_query_missing_name(tmp_path, monkeypatch):
    temp_file = tmp_path / "queries.sql"
    monkeypatch.setattr(database.repositories, "QUERIES_PATH", temp_file)
    query = """
    -- name: first_query
    SELECT 1;
    
    -- name: second_query
    SELECT 2;
    """
    temp_file.write_text(dedent(query), encoding="utf-8")    
    with pytest.raises(KeyError, match="Query 'missing_query' does not exist"):
        get_query("missing_query")

def test_load_queries_cache(tmp_path, monkeypatch):
    temp_file = tmp_path / "queries.sql"
    monkeypatch.setattr(database.repositories, "QUERIES_PATH", temp_file)
    query = """
    -- name: first_query
    SELECT 1;
    """
    temp_file.write_text(dedent(query), encoding="utf-8")
    first_result = load_queries()
    query_two = """
    -- name: first_query
    SELECT 2;
    """
    temp_file.write_text(dedent(query_two), encoding="utf-8")
    second_result = load_queries()
    assert first_result is second_result
    assert second_result["first_query"] == "SELECT 1;"
    load_queries.cache_clear()
    third_result = load_queries()
    assert third_result["first_query"] == "SELECT 2;"

# All insert topic tests

def test_insert_topic(temp_db):
    initialize_database(temp_db)
    topic_name = "lucky star"
    test_topic_id = insert_topic(temp_db, topic_name)
    query = "SELECT name FROM topics WHERE topic_id = ?"
    cursor = temp_db.execute(query, (test_topic_id,))
    row = cursor.fetchone()
    assert row == (topic_name,)
    
def test_insert_duplicate_topic(temp_db):
    initialize_database(temp_db)
    topic_name = "kagami"
    insert_topic(temp_db, topic_name)
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE constraint failed"):
        insert_topic(temp_db, topic_name)

@pytest.mark.parametrize("topic_name", [
    "",
    " ",
    "\t",
    "\n",
    "\r",
    " \t\n\r"
])
def test_invalid_topic_name(temp_db, topic_name):
    initialize_database(temp_db)
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        insert_topic(temp_db, topic_name)

def test_insert_null_topic_name(temp_db):
    initialize_database(temp_db)
    with pytest.raises(sqlite3.IntegrityError, match="NOT NULL constraint failed"):
        insert_topic(temp_db, None)
        
def test_insert_topic_rollback(temp_db):
    initialize_database(temp_db)
    topic_name = "kagami"
    topic_id = insert_topic(temp_db, topic_name)
    temp_db.rollback()
    query = "SELECT name FROM topics WHERE topic_id = ?"
    cursor = temp_db.execute(query, (topic_id,))
    row = cursor.fetchone()
    assert row is None

# All get all topics tests

def test_get_all_topics(temp_db):
    initialize_database(temp_db)
    check_topics = ["konata", "kagami", "miyuki"]
    konata_id = insert_topic(temp_db, check_topics[0])
    kagami_id = insert_topic(temp_db, check_topics[1])
    miyuki_id = insert_topic(temp_db, check_topics[2])
    expected_topics = [
        (kagami_id, "kagami"),
        (konata_id, "konata"),
        (miyuki_id, "miyuki")
        ]
    all_topics = get_all_topics(temp_db)
    assert expected_topics == all_topics
    
def test_get_all_topics_empty(temp_db):
    initialize_database(temp_db)
    no_topics = get_all_topics(temp_db)
    assert no_topics == []

# All get topic by id tests

def test_get_topic_by_id(temp_db):
    initialize_database(temp_db)
    check_topics = ["konata", "miyuki"]
    konata_id = insert_topic(temp_db, check_topics[0])
    insert_topic(temp_db, check_topics[1])
    expected_topic = (konata_id, "konata")
    id_check = get_topic_by_id(temp_db, konata_id)
    assert expected_topic == id_check

def test_get_topic_by_id_missing(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    non_id = konata_id + 1
    not_real_id = get_topic_by_id(temp_db, non_id)
    assert not_real_id is None

# All get topic by name tests

def test_get_topic_by_name(temp_db):
    initialize_database(temp_db)
    check_topics = ["konata", "miyuki"]
    konata_id = insert_topic(temp_db, check_topics[0])
    insert_topic(temp_db, check_topics[1])
    expected_topic = (konata_id, "konata")
    name_check = get_topic_by_name(temp_db, check_topics[0])
    assert expected_topic == name_check
    
def test_get_topic_by_name_missing(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    insert_topic(temp_db, check_topic[0])
    non_name = "tsukasa"
    not_real_id = get_topic_by_name(temp_db, non_name)
    assert not_real_id is None

# All update topic tests

def test_update_topic(temp_db):
    initialize_database(temp_db)
    check_topics = ["konata"]
    konata_id = insert_topic(temp_db, check_topics[0])
    update_result = update_topic(temp_db, konata_id, "tsukasa")
    expected_topic = (konata_id, "tsukasa")
    id_check = get_topic_by_id(temp_db, konata_id)
    assert update_result is True
    assert expected_topic == id_check
    
def test_update_topic_missing(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    missing_id = konata_id + 1
    update_result = update_topic(temp_db, missing_id, "tsukasa")
    expected_result = (konata_id, "konata")
    actual_result = get_topic_by_id(temp_db, konata_id)
    assert update_result is False
    assert actual_result == expected_result
    
def test_update_duplicate_topic_name(temp_db):
    initialize_database(temp_db)
    check_topics = ["konata", "miyuki"]
    konata_id = insert_topic(temp_db, check_topics[0])
    insert_topic(temp_db, check_topics[1])
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE constraint failed"):
        update_topic(temp_db, konata_id, check_topics[1])
    expected_result = (konata_id, "konata")
    actual_result = get_topic_by_id(temp_db, konata_id)
    assert actual_result == expected_result

@pytest.mark.parametrize("topic_name", [
    "",
    " ",
    "\t",
    "\n",
    "\r",
    " \t\n\r"
])
def test_update_invalid_topic_name(temp_db, topic_name):
    initialize_database(temp_db)
    check_topics = ["konata"]
    konata_id = insert_topic(temp_db, check_topics[0])
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        update_topic(temp_db, konata_id, topic_name)
    expected_result = (konata_id, "konata")
    actual_result = get_topic_by_id(temp_db, konata_id)
    assert actual_result == expected_result

def test_update_null_topic_name(temp_db):
    initialize_database(temp_db)
    check_topics = ["konata"]
    konata_id = insert_topic(temp_db, check_topics[0])
    with pytest.raises(sqlite3.IntegrityError, match="NOT NULL constraint failed"):
        update_topic(temp_db, konata_id, None)
    expected_result = (konata_id, "konata")
    actual_result = get_topic_by_id(temp_db, konata_id)
    assert actual_result == expected_result
    
def test_update_topic_rollback(temp_db):
    initialize_database(temp_db)
    check_topics = ["konata"]
    konata_id = insert_topic(temp_db, check_topics[0])
    temp_db.commit()
    update_topic(temp_db, konata_id, "tsukasa")
    assert get_topic_by_id(temp_db, konata_id) == (konata_id, "tsukasa")
    temp_db.rollback()
    expected_result = (konata_id, "konata")
    actual_result = get_topic_by_id(temp_db, konata_id)
    assert actual_result == expected_result

# All delete topic tests

def test_delete_topic(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    tsukasa_id = insert_topic(temp_db, "tsukasa")
    delete_result = delete_topic(temp_db, konata_id)
    id_check_one = get_topic_by_id(temp_db, konata_id)
    id_check_two = get_topic_by_id(temp_db, tsukasa_id)
    assert delete_result is True
    assert id_check_one is None
    assert id_check_two == (tsukasa_id, "tsukasa")
    
def test_delete_topic_missing(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    missing_id = konata_id + 1
    delete_result = delete_topic(temp_db, missing_id)
    expected_result = (konata_id, "konata")
    actual_result = get_topic_by_id(temp_db, konata_id)
    assert delete_result is False
    assert actual_result == expected_result

def test_delete_topic_with_questions(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    query = """
    INSERT INTO questions (topic_id, prompt, reference_answer)
    VALUES (?, ?, ?);
    """
    temp_db.execute(query, (konata_id, "What is 2 + 2?", "4"))
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
        delete_topic(temp_db, konata_id)
    expected_result = (konata_id, "konata")
    actual_result = get_topic_by_id(temp_db, konata_id)
    assert actual_result == expected_result

def test_topic_delete_rollback(temp_db):
    initialize_database(temp_db)
    check_topics = ["konata"]
    konata_id = insert_topic(temp_db, check_topics[0])
    temp_db.commit()
    delete_topic(temp_db, konata_id)
    assert get_topic_by_id(temp_db, konata_id) is None
    temp_db.rollback()
    expected_result = (konata_id, "konata")
    actual_result = get_topic_by_id(temp_db, konata_id)
    assert actual_result == expected_result

# All insert question tests

def test_insert_question(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    prompt = "HELP find the goat"
    reference_answer = "konata"
    konata_id = insert_topic(temp_db, check_topic[0])
    question_id = insert_question(temp_db, konata_id, prompt, reference_answer)
    query = r"""
    SELECT topic_id, prompt, reference_answer, is_active
    FROM questions
    WHERE question_id = ?;
    """
    cursor = temp_db.execute(query, (question_id,))
    row = cursor.fetchone()
    expected_answer = (konata_id, prompt, reference_answer, 1)
    assert row == expected_answer
    
def test_insert_question_missing_topic(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    missing_id = konata_id + 1
    prompt = "wake up survive sleep"
    reference_answer = "things to do today"
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
        insert_question(temp_db, missing_id, prompt, reference_answer)

@pytest.mark.parametrize("prompt", [
    "",
    " ",
    "\t",
    "\n",
    "\r",
    " \t\n\r"
])
def test_insert_question_invalid_prompt(temp_db,prompt):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    reference_answer = "misao"
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        insert_question(temp_db, konata_id, prompt, reference_answer)

@pytest.mark.parametrize("reference_answer", [
    "",
    " ",
    "\t",
    "\n",
    "\r",
    " \t\n\r"
])
def test_insert_question_invalid_reference_answer(temp_db, reference_answer):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    prompt = "lucky channel host"
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        insert_question(temp_db, konata_id, prompt, reference_answer)

@pytest.mark.parametrize("null_column", [
    "topic_id",
    "prompt",
    "reference_answer"
])
def test_insert_question_null_values(temp_db, null_column):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    correct_column = {
    "topic_id": konata_id,
    "prompt": "good prompt",
    "reference_answer": "good answer"
    }
    correct_column[null_column] = None
    with pytest.raises(sqlite3.IntegrityError, match="NOT NULL constraint failed"):
        insert_question(temp_db, **correct_column)

def test_insert_question_rollback(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    temp_db.commit()
    prompt = "ahhhhhh"
    reference_answer = "ahhhhhh"
    question_id = insert_question(temp_db, konata_id, prompt, reference_answer)
    temp_db.rollback()
    query = r"""
    SELECT question_id
    FROM questions
    WHERE question_id = ?;    
    """
    cursor = temp_db.execute(query, (question_id,))
    row = cursor.fetchone()
    assert row is None
    expected_result = (konata_id, "konata")
    actual_result = get_topic_by_id(temp_db, konata_id)
    assert actual_result == expected_result

# All get questions by topic tests

def test_get_questions_by_topic(temp_db):
    initialize_database(temp_db)
    check_topics = ["konata", "miyuki"]
    konata_id = insert_topic(temp_db, check_topics[0])
    q_id_one = insert_question(temp_db, konata_id, prompt="a", reference_answer="b")
    miyuki_id = insert_topic(temp_db, check_topics[1])
    insert_question(temp_db, miyuki_id, prompt="a", reference_answer="b")
    q_id_two = insert_question(temp_db, konata_id, prompt="yurzzz", reference_answer="eek")
    expected_list_questions = [
        (q_id_one, konata_id, "a", "b"),
        (q_id_two, konata_id, "yurzzz", "eek")
        ]
    actual_list_questions = get_questions_by_topic(temp_db, konata_id)
    assert expected_list_questions == actual_list_questions
    
def test_get_questions_by_topic_archived(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    q_id_one = insert_question(temp_db, konata_id, prompt="a", reference_answer="b")
    q_id_two = insert_question(temp_db, konata_id, prompt="yurzzz", reference_answer="eek")
    query = """
    UPDATE questions
    SET is_active = 0
    WHERE question_id = ?;
    """
    temp_db.execute(query, (q_id_two,))
    expected_answer = [(q_id_one, konata_id, "a", "b")]
    real_answer = get_questions_by_topic(temp_db, konata_id)
    assert expected_answer == real_answer

def test_get_questions_by_topic_empty(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    empty_check = get_questions_by_topic(temp_db, konata_id)
    assert empty_check == []
    
def test_get_questions_by_topic_missing(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    insert_question(temp_db, konata_id, prompt="a", reference_answer="b")
    non_id = konata_id + 1
    wrong_id = get_questions_by_topic(temp_db, non_id)
    assert wrong_id == []

# All get question by id tests

def test_get_question_by_id(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    q_id_one = insert_question(temp_db, konata_id, prompt="a", reference_answer="b")
    insert_question(temp_db, konata_id, prompt="yurzzz", reference_answer="eek")
    expected_question = (q_id_one, konata_id, "a", "b", 1)
    actual_question = get_question_by_id(temp_db, q_id_one)
    assert expected_question == actual_question

def test_get_question_by_id_missing(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    insert_question(temp_db, konata_id, prompt="a", reference_answer="b")
    question_id = insert_question(temp_db, konata_id, prompt="a", reference_answer="b")
    non_id = question_id + 1
    wrong_id = get_question_by_id(temp_db, non_id)
    assert wrong_id is None

def test_get_question_by_id_archived(temp_db):
    initialize_database(temp_db)
    check_topic = ["konata"]
    konata_id = insert_topic(temp_db, check_topic[0])
    q_id_two = insert_question(temp_db, konata_id, prompt="yurzzz", reference_answer="eek")
    query = """
    UPDATE questions
    SET is_active = 0
    WHERE question_id = ?;
    """
    temp_db.execute(query, (q_id_two,))
    expected_answer = (q_id_two, konata_id, "yurzzz", "eek", 0)
    real_answer = get_question_by_id(temp_db, q_id_two)
    assert expected_answer == real_answer
    
# All update question tests
    
def test_update_question(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    patricia_id = insert_topic(temp_db, "patricia")
    q_one_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    update = update_question(temp_db, q_one_id, patricia_id, "new", "whaa")
    actual_question = get_question_by_id(temp_db, q_one_id)
    expected_ans = (q_one_id, patricia_id, "new", "whaa", 1)
    assert update is True
    assert actual_question == expected_ans

def test_update_question_missing(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    non_id = question_id + 1
    update = update_question(temp_db, non_id, hiyori_id, "x", "d")
    actual_question = get_question_by_id(temp_db, question_id)
    expected_ans = (question_id, hiyori_id, "a", "b", 1)
    assert update is False
    assert actual_question == expected_ans

def test_update_question_archived(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    patricia_id = insert_topic(temp_db, "patricia")
    q_id_two = insert_question(temp_db, hiyori_id, prompt="yurzzz", reference_answer="eek")
    query = """
    UPDATE questions
    SET is_active = 0
    WHERE question_id = ?;
    """
    temp_db.execute(query, (q_id_two,))
    update = update_question(temp_db, q_id_two, patricia_id, "new", "answer")
    expected_answer = (q_id_two, hiyori_id, "yurzzz", "eek", 0)
    real_answer = get_question_by_id(temp_db, q_id_two)
    assert update is False
    assert expected_answer == real_answer
    
def test_update_question_missing_topic(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    non_id = hiyori_id + 1
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
        update_question(temp_db, question_id, non_id, "new", "answer")
    actual_question = get_question_by_id(temp_db, question_id)
    expected_ans = (question_id, hiyori_id, "a", "b", 1)
    assert actual_question == expected_ans

@pytest.mark.parametrize("prompt", [
    "",
    " ",
    "\t",
    "\n",
    "\r",
    " \t\n\r"
])
def test_update_question_invalid_prompt(temp_db, prompt):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        update_question(temp_db, question_id, hiyori_id, prompt, "answer")
    actual_question = get_question_by_id(temp_db, question_id)
    expected_ans = (question_id, hiyori_id, "a", "b", 1)
    assert actual_question == expected_ans

@pytest.mark.parametrize("reference_answer", [
    "",
    " ",
    "\t",
    "\n",
    "\r",
    " \t\n\r"
])
def test_update_question_invalid_reference_answer(temp_db, reference_answer):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        update_question(temp_db, question_id, hiyori_id, "new", reference_answer)
    actual_question = get_question_by_id(temp_db, question_id)
    expected_ans = (question_id, hiyori_id, "a", "b", 1)
    assert actual_question == expected_ans

@pytest.mark.parametrize("null_column", [
    "topic_id",
    "prompt",
    "reference_answer"
])
def test_update_question_null_values(temp_db, null_column):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    correct_column = {
    "topic_id": hiyori_id,
    "prompt": "a",
    "reference_answer": "b"
    }
    correct_column[null_column] = None
    with pytest.raises(sqlite3.IntegrityError, match="NOT NULL constraint failed"):
        update_question(temp_db, question_id, **correct_column)
    actual_question = get_question_by_id(temp_db, question_id)
    expected_ans = (question_id, hiyori_id, "a", "b", 1)
    assert actual_question == expected_ans

def test_update_question_rollback(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    patricia_id = insert_topic(temp_db, "patricia")
    question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    temp_db.commit()
    update_question(temp_db, question_id, patricia_id, "new prompt", "new answer")
    actual_question = get_question_by_id(temp_db, question_id)
    expected_ans = (question_id, patricia_id, "new prompt", "new answer", 1)
    assert actual_question == expected_ans
    temp_db.rollback()
    actual_question = get_question_by_id(temp_db, question_id)
    real_start = (question_id, hiyori_id, "a", "b", 1)
    assert actual_question == real_start
    
# All deactivate question tests

def test_deactivate_question(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    is_deact = deactivate_question(temp_db, question_id)
    actual_question = get_question_by_id(temp_db, question_id)
    expected_ans = (question_id, hiyori_id, "a", "b", 0)
    assert is_deact is True
    assert actual_question == expected_ans
    
def test_deactivate_question_already_archived(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    deactivate_question(temp_db, question_id)
    is_deact = deactivate_question(temp_db, question_id)
    actual_question = get_question_by_id(temp_db, question_id)
    expected_ans = (question_id, hiyori_id, "a", "b", 0)
    assert is_deact is False
    assert actual_question == expected_ans
    
def test_deactivate_question_missing(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    non_id = question_id + 1
    is_deact = deactivate_question(temp_db, non_id)
    actual_question = get_question_by_id(temp_db, question_id)
    expected_ans = (question_id, hiyori_id, "a", "b", 1)
    assert is_deact is False
    assert actual_question == expected_ans
    
def test_deactivate_question_rollback(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    temp_db.commit()
    deactivate_question(temp_db, question_id)
    actual_question = get_question_by_id(temp_db, question_id)
    assert actual_question == (question_id, hiyori_id, "a", "b", 0)
    temp_db.rollback()
    check_question = get_question_by_id(temp_db, question_id)
    assert check_question == (question_id, hiyori_id, "a", "b", 1)

# All reactivate question tests

def test_reactivate_question(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    deactivate_question(temp_db, question_id)
    is_react = reactivate_question(temp_db, question_id)
    actual_question = get_question_by_id(temp_db, question_id)
    expected_ans = (question_id, hiyori_id, "a", "b", 1)
    assert is_react is True
    assert actual_question == expected_ans
    
def test_reactivate_question_already_active(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    is_react = reactivate_question(temp_db, question_id)
    actual_question = get_question_by_id(temp_db, question_id)
    expected_ans = (question_id, hiyori_id, "a", "b", 1)
    assert is_react is False
    assert actual_question == expected_ans
    
def test_reactivate_question_missing(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    non_id = question_id + 1
    deactivate_question(temp_db, question_id)
    is_react = reactivate_question(temp_db, non_id)
    actual_question = get_question_by_id(temp_db, question_id)
    expected_ans = (question_id, hiyori_id, "a", "b", 0)
    assert is_react is False
    assert actual_question == expected_ans
    
def test_reactivate_question_rollback(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    question_id = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    deactivate_question(temp_db, question_id)
    temp_db.commit()
    reactivate_question(temp_db, question_id)
    actual_question = get_question_by_id(temp_db, question_id)
    assert actual_question == (question_id, hiyori_id, "a", "b", 1)
    temp_db.rollback()
    check_question = get_question_by_id(temp_db, question_id)
    assert check_question == (question_id, hiyori_id, "a", "b", 0)
    
# All get archived questions tests

def test_get_archived_questions(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    patricia_id = insert_topic(temp_db, "patricia")
    question_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    question_thr = insert_question(temp_db, patricia_id, prompt="q", reference_answer="t")
    deactivate_question(temp_db, question_thr)
    deactivate_question(temp_db, question_one)
    act_list = get_archived_questions(temp_db)
    expect_list = [
        (question_one, hiyori_id, "a", "b"),
        (question_thr, patricia_id, "q", "t")
        ]
    assert act_list == expect_list
    
def test_get_archived_questions_empty(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    check = get_archived_questions(temp_db)
    assert check == []
    
def test_get_archived_questions_reactivated(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    deactivate_question(temp_db, q_one)
    deactivate_question(temp_db, q_two)
    reactivate_question(temp_db, q_one)
    check = get_archived_questions(temp_db)
    expected = [(q_two, hiyori_id, "x", "d")]
    assert check == expected

# All insert attempt tests

def test_insert_attempt(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    submitted_ans = "choco"
    confidence_lvl = 80
    correctness = 0
    response_time = 5.6
    next_due_date = "2009-05-02"
    attempt_id = insert_attempt(
        temp_db, q_one, submitted_ans, confidence_lvl,
        correctness, response_time, next_due_date
    )
    query = r"""
    SELECT question_id, submitted_answer, confidence_level,
           correctness, response_time, next_due_date
    FROM attempts
    WHERE attempt_id = ?;
    """
    cursor = temp_db.execute(query, (attempt_id,))
    row = cursor.fetchone()
    expected_tuple = (
        q_one, submitted_ans, confidence_lvl,
        correctness, response_time, next_due_date
        )    
    assert row == expected_tuple
        
def test_insert_attempt_timestamp(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    submitted_ans = "choco"
    confidence_lvl = 80
    correctness = 0
    response_time = 5.6
    next_due_date = "2009-05-02"
    start_time = datetime.now(timezone.utc).replace(microsecond=0)
    attempt_id = insert_attempt(
        temp_db, q_one, submitted_ans, confidence_lvl,
        correctness, response_time, next_due_date
    )
    end_time = datetime.now(timezone.utc).replace(microsecond=0)
    query = r"""
    SELECT attempted_at
    FROM attempts
    WHERE attempt_id = ?;
    """
    cursor = temp_db.execute(query, (attempt_id,))
    row = cursor.fetchone()
    date = datetime.strptime(row[0], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    assert start_time <= date <= end_time
    
def test_insert_attempt_missing_question(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    id_fake = q_one + 1
    submitted_ans = "choco"
    confidence_lvl = 80
    correctness = 0
    response_time = 5.6
    next_due_date = "2009-05-02"
    with pytest.raises(sqlite3.IntegrityError, match = "FOREIGN KEY constraint failed"):
        insert_attempt(temp_db, id_fake, submitted_ans, confidence_lvl,
                       correctness, response_time, next_due_date)
      
@pytest.mark.parametrize("submitted_answer", [
    "",
    " ",
    "\t",
    "\n",
    "\r",
    " \t\n\r"
])
def test_insert_attempt_invalid_submitted_answer(temp_db, submitted_answer):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    confidence_lvl = 80
    correctness = 0
    response_time = 5.6
    next_due_date = "2009-05-02"
    with pytest.raises(sqlite3.IntegrityError, match = "CHECK constraint failed"):
        insert_attempt(temp_db, q_one, submitted_answer, confidence_lvl,
                       correctness, response_time, next_due_date)

@pytest.mark.parametrize("correctness", [
    -1,
    2,
    50,
    100
])
def test_insert_attempt_invalid_correctness(temp_db, correctness):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    submitted_ans = "choco"
    confidence_lvl = 80
    response_time = 5.6
    next_due_date = "2009-05-02"
    with pytest.raises(sqlite3.IntegrityError, match = "CHECK constraint failed"):
        insert_attempt(temp_db, q_one, submitted_ans, confidence_lvl,
                       correctness, response_time, next_due_date)

@pytest.mark.parametrize("confidence_level", [
    -1,
    101,
    -100,
    200
])
def test_insert_attempt_invalid_confidence_level(temp_db, confidence_level):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    submitted_ans = "choco"
    correctness = 0
    response_time = 5.6
    next_due_date = "2009-05-02"
    with pytest.raises(sqlite3.IntegrityError, match = "CHECK constraint failed"):
        insert_attempt(temp_db, q_one, submitted_ans, confidence_level,
                       correctness, response_time, next_due_date)

@pytest.mark.parametrize("response_time", [
    -0.01,
    -1,
    -60.5,
])
def test_insert_attempt_invalid_response_time(temp_db, response_time):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    submitted_ans = "choco"
    confidence_lvl = 80
    correctness = 0
    next_due_date = "2009-05-02"
    with pytest.raises(sqlite3.IntegrityError, match = "CHECK constraint failed"):
        insert_attempt(temp_db, q_one, submitted_ans, confidence_lvl,
                       correctness, response_time, next_due_date)

@pytest.mark.parametrize("confidence_level, correctness, response_time", [
    (0, 0, 0.0),
    (100, 1, 0.01),
])
def test_insert_attempt_valid_boundaries(temp_db, confidence_level, correctness,
                                         response_time):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    submitted_ans = "choco"
    next_due_date = "2009-05-02"
    attempt_id = insert_attempt(temp_db, q_one, submitted_ans, confidence_level,
                   correctness, response_time, next_due_date)
    query = r"""
    SELECT question_id, submitted_answer, confidence_level,
           correctness, response_time, next_due_date
    FROM attempts
    WHERE attempt_id = ?;
    """
    cursor = temp_db.execute(query, (attempt_id,))
    row = cursor.fetchone()
    expected_tuple = (
        q_one, submitted_ans, confidence_level,
        correctness, response_time, next_due_date
        )    
    assert row == expected_tuple

@pytest.mark.parametrize("next_due_date", [
    "2025-02-29",
    "2026-04-31",
    "2026-13-01",
    "2026-00-10",
    "12/25/2026",
    "invalid",
    "",
])
def test_insert_attempt_invalid_next_due_date(temp_db, next_due_date):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    submitted_ans = "choco"
    confidence_lvl = 80
    correctness = 0
    response_time = 5.6
    with pytest.raises(sqlite3.IntegrityError, match = "CHECK constraint failed"):
        insert_attempt(temp_db, q_one, submitted_ans, confidence_lvl,
                       correctness, response_time, next_due_date)

@pytest.mark.parametrize("null_column", [
    "question_id",
    "submitted_answer",
    "confidence_level",
    "correctness",
    "response_time",
    "next_due_date"
])
def test_insert_attempt_null_values(temp_db, null_column):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    correct_column = {
        "question_id": q_one,
        "submitted_answer": "choco",
        "confidence_level": 80,
        "correctness": 0,
        "response_time": 5.6,
        "next_due_date": "2009-05-02"
    }
    correct_column[null_column] = None
    with pytest.raises(sqlite3.IntegrityError, match = "NOT NULL constraint failed"):
        insert_attempt(temp_db, **correct_column)
        
def test_insert_attempt_rollback(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    temp_db.commit()
    one_at = insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    temp_db.rollback()
    query = r"""
    SELECT attempt_id
    FROM attempts
    WHERE attempt_id = ?;
    """
    cursor = temp_db.execute(query, (one_at,))
    row = cursor.fetchone()
    assert row is None
    
# All get attempt by id tests

def test_get_attempt_by_id(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    two_at = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    expected_tuple = (
        q_one, "z", 90,
        0, 5.6, "2009-05-02", two_at
        )
    row = get_attempt_by_id(temp_db, two_at)
    assert row[:7] == expected_tuple
    
def test_get_attempt_by_id_missing(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_at = insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    dif_id = one_at + 1
    miss = get_attempt_by_id(temp_db, dif_id)
    assert miss is None
    
# All get attempts by question tests

def test_get_attempts_by_question(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    one_at = insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    two_at = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    insert_attempt(temp_db, q_two, submitted_answer="xd", 
                   confidence_level=67, correctness=0, response_time=6.6,
                   next_due_date="2009-05-02")
    rows = get_attempts_by_question(temp_db, q_one)
    attempts = [row[6] for row in rows]
    expected_list = [two_at, one_at]
    assert attempts == expected_list

def test_get_attempts_by_question_empty(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    rows = get_attempts_by_question(temp_db, q_one)
    assert rows == []
    
def test_get_attempts_by_question_ordering(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_at = insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    two_at = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    query = """
    UPDATE attempts
    SET attempted_at = ?
    WHERE attempt_id = ?;
    """
    temp_db.execute(query, ("2026-01-02 12:00:00", one_at))
    temp_db.execute(query, ("2026-01-01 12:00:00", two_at))
    rows = get_attempts_by_question(temp_db, q_one)
    attempts = [row[6] for row in rows]
    expected_list = [one_at, two_at]
    assert attempts == expected_list

def test_get_attempts_by_question_same_timestamp(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_at = insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    two_at = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    query = """
    UPDATE attempts
    SET attempted_at = ?
    WHERE attempt_id = ?;
    """
    temp_db.execute(query, ("2026-01-02 12:00:00", one_at))
    temp_db.execute(query, ("2026-01-02 12:00:00", two_at))
    rows = get_attempts_by_question(temp_db, q_one)
    attempts = [row[6] for row in rows]
    expected_list = [two_at, one_at]
    assert attempts == expected_list
    
# All get recent attempts tests

def test_get_recent_attempts(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    two_at = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    thre_at = insert_attempt(temp_db, q_two, submitted_answer="xd", 
                   confidence_level=67, correctness=0, response_time=6.6,
                   next_due_date="2009-05-02")
    rows = get_recent_attempts(temp_db, limit=2)
    attempts = [row[6] for row in rows]
    expected_list = [thre_at, two_at]
    assert attempts == expected_list
    
def test_get_recent_attempts_default_limit(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    atm_id = []
    for i in range(12):
        atm = insert_attempt(temp_db, q_one, submitted_answer="z",
                       confidence_level=90, correctness=0, response_time=6.7, 
                       next_due_date="2009-05-02")
        atm_id.append(atm)
    rows = get_recent_attempts(temp_db)
    attempts = [row[6] for row in rows]
    expected_list = atm_id[::-1][:10]
    assert attempts == expected_list
    
def test_get_recent_attempts_empty(temp_db):
    initialize_database(temp_db)
    recent = get_recent_attempts(temp_db)
    assert recent == []


def test_get_recent_attempts_exceeds_available(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_at = insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    two_at = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    rows = get_recent_attempts(temp_db, limit=20)
    attempts = [row[6] for row in rows]
    expected_list = [two_at, one_at]
    assert attempts == expected_list

def test_get_recent_attempts_zero_limit(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    recent = get_recent_attempts(temp_db, limit=0)
    assert recent == []

@pytest.mark.parametrize("limit", [
    -1,
    -10,
    -10000,
])
def test_get_recent_attempts_negative_limit(temp_db, limit):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="Recent attempt limit"):
        get_recent_attempts(temp_db, limit)
        
# All get attempts by date range tests

def test_get_attempts_by_date_range(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_at = insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    two_at = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    thre_at = insert_attempt(temp_db, q_one, submitted_answer="xd", 
                   confidence_level=67, correctness=0, response_time=6.6,
                   next_due_date="2009-05-02")
    four_at = insert_attempt(temp_db, q_one, submitted_answer="sd", 
                   confidence_level=67, correctness=0, response_time=6.6,
                   next_due_date="2009-05-02")
    query = """
    UPDATE attempts
    SET attempted_at = ?
    WHERE attempt_id = ?;
    """
    temp_db.execute(query, ("2026-01-01 12:00:00", one_at))
    temp_db.execute(query, ("2026-01-02 12:00:00", two_at))
    temp_db.execute(query, ("2026-01-03 12:00:00", thre_at))
    temp_db.execute(query, ("2026-01-04 12:00:00", four_at))
    rows = get_attempts_by_date_range(temp_db, "2026-01-02", "2026-01-03")
    attempts = [row[6] for row in rows]
    expected_list = [thre_at, two_at]
    assert attempts == expected_list

def test_get_attempts_by_date_range_same_day(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_at = insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    two_at = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    thre_at = insert_attempt(temp_db, q_one, submitted_answer="xd", 
                   confidence_level=67, correctness=0, response_time=6.6,
                   next_due_date="2009-05-02")
    query = """
    UPDATE attempts
    SET attempted_at = ?
    WHERE attempt_id = ?;
    """
    temp_db.execute(query, ("2026-01-01 00:00:00", one_at))
    temp_db.execute(query, ("2026-01-01 23:59:59", two_at))
    temp_db.execute(query, ("2026-01-02 00:00:00", thre_at))
    rows = get_attempts_by_date_range(temp_db, "2026-01-01", "2026-01-01")
    attempts = [row[6] for row in rows]
    expected_list = [two_at, one_at]
    assert attempts == expected_list

def test_get_attempts_by_date_range_empty(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_at = insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    query = """
    UPDATE attempts
    SET attempted_at = ?
    WHERE attempt_id = ?;
    """
    temp_db.execute(query, ("2026-01-01 12:00:00", one_at))
    rows = get_attempts_by_date_range(temp_db, "2026-02-01", "2026-02-28")
    assert rows == []

@pytest.mark.parametrize("start_date, end_date", [
    ("2026-02-29", "2026-03-01"),
    ("2026-02-01", "2026-02-29"),
    ("2026-13-01", "2026-12-31"),
    ("2026-01-01", "2026-04-31"),
    ("invalid", "2026-01-01"),
    ("2026-01-01", "")
])
def test_get_attempts_by_date_range_invalid_dates(temp_db, start_date, end_date):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="invalid format"):
        get_attempts_by_date_range(temp_db, start_date, end_date)

@pytest.mark.parametrize("start_date, end_date", [
    ("20260101", "2026-01-31"),
    ("2026-01-01", "20260131"),
    ("2026-W02-1", "2026-01-31"),
    ("2026-01-01", "2026-W03-1"),
])
def test_get_attempts_by_date_range_invalid_format(temp_db, start_date, end_date):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        get_attempts_by_date_range(temp_db, start_date, end_date)
        
def test_get_attempts_by_date_range_reversed(temp_db):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="Start date cannot be later"):
        get_attempts_by_date_range(temp_db, start_date="2026-02-01", 
                                   end_date="2026-01-01")
        
# All upsert review schedule tests

def test_upsert_review_schedule_insert(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    review = upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-05", 
                           review_interval=3, consecutive_correct=2)
    assert review is True
    query = """
    SELECT question_id, next_due_date, review_interval, consecutive_correct
    FROM review_schedules
    WHERE question_id = ?
    """
    cursor = temp_db.execute(query, (q_one,))
    row = cursor.fetchone()
    expected_tuple = (
        q_one, "2026-01-05", 3, 2
        )
    assert row == expected_tuple
    
def test_upsert_review_schedule_update(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-05", 
                           review_interval=3, consecutive_correct=2)
    review_two = upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-12", 
                           review_interval=7, consecutive_correct=3)
    assert review_two is True
    query = """
    SELECT question_id, next_due_date, review_interval, consecutive_correct
    FROM review_schedules
    WHERE question_id = ?
    """
    cursor = temp_db.execute(query, (q_one,))
    rows = cursor.fetchall()
    expected_list = [(q_one, "2026-01-12", 7, 3)]
    assert rows == expected_list

def test_upsert_review_schedule_missing_question(temp_db):
    initialize_database(temp_db)
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
        upsert_review_schedule(temp_db, question_id=999, next_due_date="2026-01-05", 
                               review_interval=3, consecutive_correct=2)
    
@pytest.mark.parametrize("review_interval", [
    0,
    -1,
    -7,
    -100
])
def test_upsert_review_schedule_invalid_interval(temp_db, review_interval):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-05",
                       review_interval=review_interval, consecutive_correct=2)

@pytest.mark.parametrize("consecutive_correct", [
    -1,
    -5,
    -100,
])
def test_upsert_review_schedule_invalid_consecutive_correct(temp_db, consecutive_correct):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-05",
                       review_interval=3, consecutive_correct=consecutive_correct)


def test_upsert_review_schedule_valid_boundaries(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    review = upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-05", 
                           review_interval=1, consecutive_correct=0)
    assert review is True
    query = """
    SELECT question_id, next_due_date, review_interval, consecutive_correct
    FROM review_schedules
    WHERE question_id = ?
    """
    cursor = temp_db.execute(query, (q_one,))
    rows = cursor.fetchall()
    expected_list = [(q_one, "2026-01-05", 1, 0)]
    assert rows == expected_list

@pytest.mark.parametrize("next_due_date", [
    "2025-02-29",
    "2026-04-31",
    "2026-13-01",
    "2026-00-10",
    "12/25/2026",
    "invalid",
    "",
])
def test_upsert_review_schedule_invalid_next_due_date(temp_db, next_due_date):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        upsert_review_schedule(temp_db, q_one, next_due_date=next_due_date,
                       review_interval=3, consecutive_correct=0)
        
@pytest.mark.parametrize("null_column", [
    "next_due_date",
    "review_interval",
    "consecutive_correct",
])
def test_upsert_review_schedule_null_values(temp_db, null_column):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    correct_column = {
        "question_id": q_one,
        "next_due_date": "2025-02-28",
        "review_interval": 1,
        "consecutive_correct": 1,
    }
    correct_column[null_column] = None
    with pytest.raises(sqlite3.IntegrityError, match = "NOT NULL constraint failed"):
        upsert_review_schedule(temp_db, **correct_column)

def test_upsert_review_schedule_rollback(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-05", 
                           review_interval=3, consecutive_correct=2)
    temp_db.commit()
    review = upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-12", 
                           review_interval=7, consecutive_correct=3)
    assert review is True
    temp_db.rollback()
    query = r"""
    SELECT question_id, next_due_date, review_interval, consecutive_correct
    FROM review_schedules
    WHERE question_id = ?;
    """
    cursor = temp_db.execute(query, (q_one,))
    row = cursor.fetchone()
    expected_tuple = (q_one, "2026-01-05", 3, 2)
    assert row == expected_tuple

# All get review schedule tests

def test_get_review_schedule(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-05", 
                           review_interval=3, consecutive_correct=2)
    upsert_review_schedule(temp_db, q_two, next_due_date="2026-01-12", 
                           review_interval=7, consecutive_correct=3)
    row = get_review_schedule(temp_db, q_two)
    expected = (q_two, "2026-01-12", 7, 3)
    assert row == expected
    
def test_get_review_schedule_missing(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    row = get_review_schedule(temp_db, q_one)
    assert row is None
    
# All get due questions tests

def test_get_due_questions(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    q_thr = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-10", 
                           review_interval=3, consecutive_correct=2)
    upsert_review_schedule(temp_db, q_two, next_due_date="2026-01-05", 
                           review_interval=7, consecutive_correct=3)
    upsert_review_schedule(temp_db, q_thr, next_due_date="2026-01-15", 
                           review_interval=3, consecutive_correct=2)
    rows = get_due_questions(temp_db, "2026-01-10")
    questions = [row[0] for row in rows]
    expected_list = [q_two, q_one]
    assert questions == expected_list
    
def test_get_due_questions_archived(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    upsert_review_schedule(temp_db, q_one, next_due_date="2024-01-10", 
                           review_interval=3, consecutive_correct=2)
    upsert_review_schedule(temp_db, q_two, next_due_date="2024-01-05", 
                           review_interval=7, consecutive_correct=3)
    deactivate_question(temp_db, q_one)
    rows = get_due_questions(temp_db, "2026-01-10")
    questions = [row[0] for row in rows]
    expected_list = [q_two]
    assert questions == expected_list
    
def test_get_due_questions_without_schedule(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-05", 
                           review_interval=3, consecutive_correct=2)
    rows = get_due_questions(temp_db, "2026-01-10")
    questions = [row[0] for row in rows]
    expected_list = [q_one]
    assert questions == expected_list
    
def test_get_due_questions_same_date(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-05", 
                           review_interval=3, consecutive_correct=2)
    upsert_review_schedule(temp_db, q_two, next_due_date="2026-01-05", 
                           review_interval=7, consecutive_correct=3)
    rows = get_due_questions(temp_db, "2026-01-10")
    questions = [row[0] for row in rows]
    expected_list = [q_one, q_two]
    assert questions == expected_list

def test_get_due_questions_empty(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-15", 
                           review_interval=3, consecutive_correct=2)
    rows = get_due_questions(temp_db, "2026-01-10")
    assert rows == []
    
@pytest.mark.parametrize("current_date", [
    "2026-02-29",
    "2026-13-01",
    "2026-04-31",
    "invalid",
    "",
])
def test_get_due_questions_invalid_date(temp_db, current_date):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="invalid format"):
        get_due_questions(temp_db, current_date)
        
@pytest.mark.parametrize("current_date", [
    "20260105",
    "2026-W02-1"
])
def test_get_due_questions_invalid_format(temp_db, current_date):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        get_due_questions(temp_db, current_date)
        
# All get new questions tests

def test_get_new_questions(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    q_thr = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_two, submitted_answer="d",
               confidence_level=90, correctness=1,
               response_time=5.6, next_due_date="2026-01-10")
    rows = get_new_questions(temp_db)
    questions = [row[0] for row in rows]
    expected_list = [q_one, q_thr]
    assert questions == expected_list
    
def test_get_new_questions_archived(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    deactivate_question(temp_db, q_one)
    rows = get_new_questions(temp_db)
    questions = [row[0] for row in rows]
    expected_list = [q_two]
    assert questions == expected_list
    
def test_get_new_questions_empty(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="d",
               confidence_level=90, correctness=1,
               response_time=5.6, next_due_date="2026-01-10")
    rows = get_new_questions(temp_db)
    assert rows == []
    
# All due question count tests

def test_get_due_question_count(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    q_thr = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-10", 
                           review_interval=3, consecutive_correct=2)
    upsert_review_schedule(temp_db, q_two, next_due_date="2026-01-05", 
                           review_interval=7, consecutive_correct=3)
    upsert_review_schedule(temp_db, q_thr, next_due_date="2026-01-15", 
                           review_interval=3, consecutive_correct=2)
    count = get_due_question_count(temp_db, "2026-01-10")
    assert count == 2
    
def test_get_due_question_count_archived(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    upsert_review_schedule(temp_db, q_one, next_due_date="2024-01-10", 
                           review_interval=3, consecutive_correct=2)
    upsert_review_schedule(temp_db, q_two, next_due_date="2024-01-05", 
                           review_interval=7, consecutive_correct=3)
    deactivate_question(temp_db, q_one)
    count = get_due_question_count(temp_db, "2026-01-10")
    assert count == 1

def test_get_due_question_count_empty(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    upsert_review_schedule(temp_db, q_one, next_due_date="2026-01-15", 
                           review_interval=3, consecutive_correct=2)
    count = get_due_question_count(temp_db, "2026-01-10")
    assert count == 0
    
@pytest.mark.parametrize("current_date", [
    "2026-02-29",
    "2026-13-01",
    "2026-04-31",
    "invalid",
    "",
])
def test_get_due_question_count_invalid_date(temp_db, current_date):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="invalid format"):
        get_due_question_count(temp_db, current_date)
        
@pytest.mark.parametrize("current_date", [
    "20260105",
    "2026-W02-1"
])
def test_get_due_question_count_invalid_format(temp_db, current_date):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        get_due_question_count(temp_db, current_date)

# All get new question count tests

def test_get_new_question_count(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_two, submitted_answer="a", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    count = get_new_question_count(temp_db)
    assert count == 2
    
def test_get_new_question_count_archived(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    deactivate_question(temp_db, q_one)
    count = get_new_question_count(temp_db)
    assert count == 1

def test_get_new_question_count_empty(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=0, response_time=5.6,
                   next_due_date="2009-05-02")
    count = get_new_question_count(temp_db)
    assert count == 0

# All overall performance tests

def test_get_overall_performance(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="x", reference_answer="d")
    insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=1, response_time=2.5,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_two, submitted_answer="a", 
                   confidence_level=70, correctness=0, response_time=4.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_two, submitted_answer="a", 
                   confidence_level=75, correctness=1, response_time=3.5,
                   next_due_date="2027-05-02")
    over_perf = get_overall_performance(temp_db)
    expected_perf = (3, 2, 66.67, 78.33, 3.33)
    assert over_perf == expected_perf
    
def test_get_overall_performance_empty(temp_db):
    initialize_database(temp_db)
    over_perf = get_overall_performance(temp_db)
    expected_perf = (0, 0, 0, 0, 0)
    assert over_perf == expected_perf
    
@pytest.mark.parametrize("correctness, expected_accuracy", [
    (0, 0.0),
    (1, 100.0)
])
def test_get_overall_performance_accuracy_boundaries(temp_db, correctness, 
                                                     expected_accuracy):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=correctness, response_time=2.5,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=correctness, response_time=2.5,
                   next_due_date="2027-05-02")
    over_perf = get_overall_performance(temp_db)
    assert over_perf[2] == expected_accuracy
    
# All get topic performance tests

def test_get_topic_performance(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    konata_id = insert_topic(temp_db, "konata")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, konata_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=1, response_time=2.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=70, correctness=0, response_time=4.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_two, submitted_answer="a", 
                   confidence_level=80, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    t_perf = get_topic_performance(temp_db)
    expected_perf = [
        (hiyori_id, "hiyori", 2, 1, 50.0, 80.0, 3.0),
        (konata_id, "konata", 1, 1, 100.0, 80.0, 3.0)
    ]
    assert t_perf == expected_perf
    
def test_get_topic_performance_without_attempts(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    konata_id = insert_topic(temp_db, "konata")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_question(temp_db, konata_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=1, response_time=2.0,
                   next_due_date="2027-05-02")
    t_perf = get_topic_performance(temp_db)
    topic_ids = [row[0] for row in t_perf]
    assert topic_ids == [hiyori_id]
    
def test_get_topic_performance_same_accuracy(temp_db):
    initialize_database(temp_db)
    konata_id = insert_topic(temp_db, "konata")
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, konata_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_two, submitted_answer="a", 
                   confidence_level=90, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    t_perf = get_topic_performance(temp_db)
    topic_names = [row[1] for row in t_perf]
    assert topic_names == ["hiyori", "konata"]
    
def test_get_topic_performance_empty(temp_db):
    initialize_database(temp_db)
    perf = get_topic_performance(temp_db)
    assert perf == []

# All get question performance tests

def test_get_question_performance(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="z", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=1, response_time=2.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="g", 
                   confidence_level=70, correctness=0, response_time=4.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_two, submitted_answer="z", 
                   confidence_level=80, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_two, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=5.0,
                   next_due_date="2027-05-02")
    real_perf = get_question_performance(temp_db, min_attempts=2)
    expected = [
    (q_one, "hiyori", "a", 2, 1, 50.0, 80.0, 3.0),
    (q_two, "hiyori", "z", 2, 2, 100.0, 85.0, 4.0)
    ]
    assert real_perf == expected
    
def test_get_question_performance_default_min_attempts(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="z", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=90, correctness=1, response_time=2.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="g", 
                   confidence_level=70, correctness=0, response_time=4.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=80, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_two, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=5.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_two, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=5.0,
                   next_due_date="2027-05-02")
    real_perf = get_question_performance(temp_db)
    question_ids = [row[0] for row in real_perf]
    assert question_ids == [q_one]
    
def test_get_question_performance_archived(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="z", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=80, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_two, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=5.0,
                   next_due_date="2027-05-02")
    deactivate_question(temp_db, q_one)
    real_perf = get_question_performance(temp_db, min_attempts=1)
    question_ids = [row[0] for row in real_perf]
    assert question_ids == [q_two]
    
def test_get_question_performance_same_accuracy(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="z", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=80, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_two, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=5.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_two, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=5.0,
                   next_due_date="2027-05-02")
    real_perf = get_question_performance(temp_db, min_attempts=1)
    question_ids = [row[0] for row in real_perf]
    assert question_ids == [q_two, q_one]
    
@pytest.mark.parametrize("min_attempts", [
    0,
    -1,
    -5,
    -100
])
def test_get_question_performance_invalid_min_attempts(temp_db, min_attempts):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="At least one attempt"):
        get_question_performance(temp_db, min_attempts)

def test_get_question_performance_empty(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=80, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    zero = get_question_performance(temp_db)
    assert zero == []

# All get high confidence mistakes tests

def test_get_high_confidence_mistakes(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    first_id = insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=80, correctness=0, response_time=2.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="g", 
                   confidence_level=79, correctness=0, response_time=4.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=95, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    four_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=0, response_time=5.0,
                   next_due_date="2027-05-02")
    real_mist = get_high_confidence_mistakes(temp_db)
    attempt_ids = [row[0] for row in real_mist]
    assert attempt_ids == [four_id, first_id]
    
def test_get_high_confidence_mistakes_custom_threshold(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="a", 
                   confidence_level=89, correctness=0, response_time=2.0,
                   next_due_date="2027-05-02")
    sec_id = insert_attempt(temp_db, q_one, submitted_answer="g", 
                   confidence_level=90, correctness=0, response_time=4.0,
                   next_due_date="2027-05-02")
    thr_id = insert_attempt(temp_db, q_one, submitted_answer="z",
                        confidence_level=95, correctness=0, response_time=3.0,
                        next_due_date="2027-05-02")
    real_mist = get_high_confidence_mistakes(temp_db, confidence_threshold=90)
    attempt_ids = [row[0] for row in real_mist]
    assert attempt_ids == [thr_id, sec_id]
    
def test_get_high_confidence_mistakes_archived(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="z", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=95, correctness=0, response_time=3.0,
                   next_due_date="2027-05-02")
    sec_id = insert_attempt(temp_db, q_two, submitted_answer="z", 
                   confidence_level=95, correctness=0, response_time=5.0,
                   next_due_date="2027-05-02")
    deactivate_question(temp_db, q_one)
    real_mist = get_high_confidence_mistakes(temp_db)
    attempt_ids = [row[0] for row in real_mist]
    assert attempt_ids == [sec_id]

def test_get_high_confidence_mistakes_same_confidence(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=95, correctness=0, response_time=3.0,
                   next_due_date="2027-05-02")
    sec_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=95, correctness=0, response_time=5.0,
                   next_due_date="2027-05-02")
    query = """
    UPDATE attempts
    SET attempted_at = ?
    WHERE attempt_id = ?;
    """
    
    temp_db.execute(query, ("2026-01-02 12:00:00", one_id))
    temp_db.execute(query, ("2026-01-01 12:00:00", sec_id))
    real_mist = get_high_confidence_mistakes(temp_db)
    attempt_ids = [row[0] for row in real_mist]
    assert attempt_ids == [one_id, sec_id]

@pytest.mark.parametrize("confidence_threshold", [
    -1,
    -100,
    101,
    200
])
def test_get_high_confidence_mistakes_invalid_threshold(temp_db, confidence_threshold):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="Confidence threshold must be between"):
        get_high_confidence_mistakes(temp_db, confidence_threshold)
        
@pytest.mark.parametrize("confidence_threshold", [
    0,
    100
])
def test_get_high_confidence_mistakes_valid_boundaries(temp_db, confidence_threshold):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=confidence_threshold, correctness=0, response_time=3.0,
                   next_due_date="2027-05-02")
    real_mist = get_high_confidence_mistakes(temp_db, confidence_threshold)
    attempt_id = [row[0] for row in real_mist]
    assert attempt_id == [one_id]

def test_get_high_confidence_mistakes_empty(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=40, correctness=0, response_time=3.0,
                   next_due_date="2027-05-02")
    real_mist = get_high_confidence_mistakes(temp_db)
    assert real_mist == []
    
# All get confidence accuracy tests

def test_get_confidence_accuracy(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=49, correctness=0, response_time=3.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=50, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=79, correctness=0, response_time=3.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=80, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    real_acc = get_confidence_accuracy(temp_db)
    expected_acc = [
    ("High", 1, 1, 100.0, 80.0),
    ("Medium", 2, 1, 50.0, 64.5),
    ("Low", 1, 0, 0.0, 49.0)
    ]
    assert real_acc == expected_acc
    
def test_get_confidence_accuracy_custom_thresholds(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=55, correctness=0, response_time=3.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=85, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=95, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    real_acc = get_confidence_accuracy(temp_db, high_confidence_threshold=90,
                                       medium_confidence_threshold=60)
    expected_acc = [
    ("High", 1, 1, 100.0, 95.0),
    ("Medium", 1, 1, 100.0, 85.0),
    ("Low", 1, 0, 0.0, 55.0)
    ]
    assert real_acc == expected_acc
    
@pytest.mark.parametrize("high_threshold", [
    -1,
    -100,
    101,
    200
])
def test_get_confidence_accuracy_invalid_high_threshold(temp_db, high_threshold):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="High confidence threshold must be between"):
        get_confidence_accuracy(temp_db, high_confidence_threshold=high_threshold)
        
@pytest.mark.parametrize("medium_threshold", [
    -1,
    -100,
    101,
    200
])
def test_get_confidence_accuracy_invalid_medium_threshold(temp_db, medium_threshold):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="Medium confidence threshold must be between"):
        get_confidence_accuracy(temp_db, medium_confidence_threshold=medium_threshold)
        
@pytest.mark.parametrize("high_threshold, medium_threshold", [
    (80, 80),
    (50,80),
    (0, 0),
    (100, 100),
    (20, 90)
])
def test_get_confidence_accuracy_invalid_threshold_order(temp_db, medium_threshold,
                                                          high_threshold):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="Medium confidence threshold must be lower"):
        get_confidence_accuracy(temp_db, medium_confidence_threshold=medium_threshold,
                                high_confidence_threshold=high_threshold)

def test_get_confidence_accuracy_empty(temp_db):
    initialize_database(temp_db)
    acc = get_confidence_accuracy(temp_db)
    assert acc == []
    
# All get daily performance tests 

def test_get_daily_performance(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=2.0,
                   next_due_date="2027-05-02")
    sec_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=70, correctness=0, response_time=4.0,
                   next_due_date="2027-05-02")
    thr_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=80, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    query = """
    UPDATE attempts
    SET attempted_at = ?
    WHERE attempt_id = ?;
    """
    
    temp_db.execute(query, ("2026-01-01 09:00:00", one_id))
    temp_db.execute(query, ("2026-01-01 15:00:00", sec_id))
    temp_db.execute(query, ("2026-01-03 12:00:00", thr_id))
    daily_perf = get_daily_performance(temp_db, "2026-01-01", "2026-01-03")
    expected_perf = [
        ("2026-01-01", 2, 1, 50.0, 80.0, 3.0),
        ("2026-01-03", 1, 1, 100.0, 80.0, 3.0)
    ]
    assert daily_perf == expected_perf
    
def test_get_daily_performance_date_range(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=2.0,
                   next_due_date="2027-05-02")
    sec_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=70, correctness=0, response_time=4.0,
                   next_due_date="2027-05-02")
    thr_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=80, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    four_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=80, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    query = """
    UPDATE attempts
    SET attempted_at = ?
    WHERE attempt_id = ?;
    """
    
    temp_db.execute(query, ("2026-01-01 12:00:00", one_id))
    temp_db.execute(query, ("2026-01-02 12:00:00", sec_id))
    temp_db.execute(query, ("2026-01-03 12:00:00", thr_id))
    temp_db.execute(query, ("2026-01-04 12:00:00", four_id))
    daily_perf = get_daily_performance(temp_db, "2026-01-02", "2026-01-03")
    study_dates = [row[0] for row in daily_perf]
    assert study_dates == ["2026-01-02", "2026-01-03"]
    
def test_get_daily_performance_same_day(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=2.0,
                   next_due_date="2027-05-02")
    sec_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=70, correctness=0, response_time=4.0,
                   next_due_date="2027-05-02")
    query = """
    UPDATE attempts
    SET attempted_at = ?
    WHERE attempt_id = ?;
    """
    temp_db.execute(query, ("2026-01-02 00:00:00", one_id))
    temp_db.execute(query, ("2026-01-02 23:59:59", sec_id))
    daily_perf = get_daily_performance(temp_db, "2026-01-02", "2026-01-02")
    assert len(daily_perf) == 1
    assert daily_perf[0][0] == "2026-01-02"
    assert daily_perf[0][1] == 2

def test_get_daily_performance_empty(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=2.0,
                   next_due_date="2027-05-02")
    query = """
    UPDATE attempts
    SET attempted_at = ?
    WHERE attempt_id = ?;
    """
    temp_db.execute(query, ("2026-01-02 00:00:00", one_id))
    daily_perf = get_daily_performance(temp_db, "2026-02-01", "2026-02-28")
    assert daily_perf == []

@pytest.mark.parametrize("start_date, end_date", [
    ("2026-02-29", "2026-03-01"),
    ("2026-01-01", "2026-04-31"),
    ("invalid", "2026-01-01"),
    ("2026-01-01", "")
])
def test_get_daily_performance_invalid_dates(temp_db, start_date,
                                             end_date):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="invalid format"):
        get_daily_performance(temp_db, start_date=start_date,
                              end_date=end_date)
        
@pytest.mark.parametrize("start_date, end_date", [
    ("20260101", "2026-01-31"),
    ("2026-01-01", "20260131"),
    ("2026-W02-1", "2026-01-31"),
    ("2026-01-01", "2026-W03-1"),
])
def test_get_daily_performance_invalid_format(temp_db, start_date,
                                             end_date):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        get_daily_performance(temp_db, start_date=start_date,
                              end_date=end_date)

def test_get_daily_performance_reversed(temp_db):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="Start date cannot be later"):
        get_daily_performance(temp_db, start_date="2026-02-01",
                              end_date="2026-01-01")

# All get topic progress tests

def test_get_topic_progress(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="z", reference_answer="b")
    insert_question(temp_db, hiyori_id, prompt="l", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=2.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_two, submitted_answer="z", 
                   confidence_level=70, correctness=0, response_time=4.0,
                   next_due_date="2027-05-02")
    prog = get_topic_progress(temp_db)
    expected_prog = [(hiyori_id, "hiyori", 3, 2, 1)]
    assert prog == expected_prog
    
def test_get_topic_progress_multiple_attempts(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    insert_question(temp_db, hiyori_id, prompt="z", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=2.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=2.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=2.0,
                   next_due_date="2027-05-02")
    prog = get_topic_progress(temp_db)
    expected_prog = [(hiyori_id, "hiyori", 2, 1, 1)]
    assert prog == expected_prog
    
def test_get_topic_progress_archived(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    q_two = insert_question(temp_db, hiyori_id, prompt="z", reference_answer="b")
    insert_question(temp_db, hiyori_id, prompt="x", reference_answer="b")
    insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=2.0,
                   next_due_date="2027-05-02")
    insert_attempt(temp_db, q_two, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=2.0,
                   next_due_date="2027-05-02")
    deactivate_question(temp_db, q_one)
    prog = get_topic_progress(temp_db)
    expected_prog = [(hiyori_id, "hiyori", 2, 1, 1)]
    assert prog == expected_prog
    
def test_get_topic_progress_without_questions(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    prog = get_topic_progress(temp_db)
    expected_prog = [(hiyori_id, "hiyori", 0, 0, 0)]
    assert prog == expected_prog
    
def test_get_topic_progress_ordering(temp_db):
    initialize_database(temp_db)
    insert_topic(temp_db, "konata")
    insert_topic(temp_db, "hiyori")
    insert_topic(temp_db, "akari")
    prog = get_topic_progress(temp_db)
    topic_names = [row[1] for row in prog]
    assert topic_names == ["akari", "hiyori", "konata"]
    
def test_get_topic_progress_empty(temp_db):
    initialize_database(temp_db)
    prog = get_topic_progress(temp_db)
    assert prog == []

# All performance trends tests

def test_get_performance_trends(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=60, correctness=0, response_time=6.0,
                   next_due_date="2027-05-02")
    sec_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=80, correctness=1, response_time=4.0,
                   next_due_date="2027-05-02")
    thr_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    four_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=100, correctness=1, response_time=1.0,
                   next_due_date="2027-05-02")
    query = """
    UPDATE attempts
    SET attempted_at = ?
    WHERE attempt_id = ?;
    """
    temp_db.execute(query, ("2026-01-01 12:00:00", one_id))
    temp_db.execute(query, ("2026-01-02 12:00:00", sec_id))
    temp_db.execute(query, ("2026-01-03 12:00:00", thr_id))
    temp_db.execute(query, ("2026-01-04 12:00:00", four_id))
    perf_trend = get_performance_trends(temp_db,
                                        previous_start_date="2026-01-01",
                                        previous_end_date="2026-01-02",
                                        current_start_date="2026-01-03",
                                        current_end_date="2026-01-04"
                                        )
    expected = (
        2, 2, 0,
        50.0, 100.0, 50.0,
        70.0, 95.0, 25.0,
        5.0, 2.0, -3.0
    )
    assert perf_trend == expected

def test_get_performance_trends_empty(temp_db):
    initialize_database(temp_db)
    perf_trend = get_performance_trends(temp_db,
                                        previous_start_date="2026-01-01",
                                        previous_end_date="2026-01-02",
                                        current_start_date="2026-01-03",
                                        current_end_date="2026-01-04"
                                        )
    expected = (
        0, 0, 0,
        None, None, None,
        None, None, None,
        None, None, None
    )
    assert perf_trend == expected

def test_get_performance_trends_empty_previous_period(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    query = """
    UPDATE attempts
    SET attempted_at = ?
    WHERE attempt_id = ?;
    """
    
    temp_db.execute(query, ("2026-01-03 12:00:00", one_id))
    perf_trend = get_performance_trends(temp_db,
                                        previous_start_date="2026-01-01",
                                        previous_end_date="2026-01-02",
                                        current_start_date="2026-01-03",
                                        current_end_date="2026-01-04"
                                        )
    expected = (
        0, 1, 1,
        None, 100.0, None,
        None, 90.0, None,
        None, 3.0, None
    )
    assert perf_trend == expected
    
def test_get_performance_trends_empty_current_period(temp_db):
    initialize_database(temp_db)
    hiyori_id = insert_topic(temp_db, "hiyori")
    q_one = insert_question(temp_db, hiyori_id, prompt="a", reference_answer="b")
    one_id = insert_attempt(temp_db, q_one, submitted_answer="z", 
                   confidence_level=90, correctness=1, response_time=3.0,
                   next_due_date="2027-05-02")
    query = """
    UPDATE attempts
    SET attempted_at = ?
    WHERE attempt_id = ?;
    """
    
    temp_db.execute(query, ("2026-01-01 12:00:00", one_id))
    perf_trend = get_performance_trends(temp_db,
                                        previous_start_date="2026-01-01",
                                        previous_end_date="2026-01-02",
                                        current_start_date="2026-01-03",
                                        current_end_date="2026-01-04"
                                        )
    expected = (
        1, 0, -1,
        100.0, None, None,
        90.0, None, None,
        3.0, None, None
    )
    assert perf_trend == expected

@pytest.mark.parametrize("previous_end_date, current_start_date", [
    ("2026-01-05", "2026-01-05"),
    ("2026-01-07", "2026-01-03"),
    ("2026-01-09", "2026-01-02")
])
def test_get_performance_trends_overlapping_periods(temp_db,
                                                    previous_end_date,
                                                    current_start_date):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="Previous period must end before"):
        get_performance_trends(temp_db,
                               previous_start_date="2026-01-01",
                               previous_end_date=previous_end_date,
                               current_start_date=current_start_date,
                               current_end_date="2026-01-10"
                               )

def test_get_performance_trends_reversed_periods(temp_db):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="Previous period must end before"):
        get_performance_trends(temp_db,
                               previous_start_date="2026-01-05",
                               previous_end_date="2026-01-06",
                               current_start_date="2026-01-01",
                               current_end_date="2026-01-02"
                               )

@pytest.mark.parametrize("previous_start_date, previous_end_date, current_start_date, current_end_date", [
    ("2026-01-05", "2026-01-01", "2026-01-06", "2026-01-10"),
    ("2026-01-01", "2026-01-05", "2026-01-10", "2026-01-06")
])
def test_get_performance_trends_reversed_dates(temp_db,
                                               previous_start_date,
                                               previous_end_date,
                                               current_start_date,
                                               current_end_date):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="Start date cannot be later than the end date"):
        get_performance_trends(temp_db,
                               previous_start_date=previous_start_date,
                               previous_end_date=previous_end_date,
                               current_start_date=current_start_date,
                               current_end_date=current_end_date
                               )

@pytest.mark.parametrize("previous_start_date, previous_end_date, current_start_date, current_end_date", [
    ("2026-02-30", "2026-03-05", "2026-03-06", "2026-03-10"),
    ("2026-02-01", "2026-02-30", "2026-03-06", "2026-03-10"),
    ("2026-02-01", "2026-02-05", "2026-02-30", "2026-03-10"),
    ("2026-02-01", "2026-02-05", "2026-03-06", "2026-03-32")
])
def test_get_performance_trends_invalid_dates(temp_db,
                                               previous_start_date,
                                               previous_end_date,
                                               current_start_date,
                                               current_end_date):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="Date is in an invalid format"):
        get_performance_trends(temp_db,
                               previous_start_date=previous_start_date,
                               previous_end_date=previous_end_date,
                               current_start_date=current_start_date,
                               current_end_date=current_end_date
                               )

@pytest.mark.parametrize("previous_start_date, previous_end_date, current_start_date, current_end_date", [
    ("20260101", "2026-01-05", "2026-01-06", "2026-01-10"),
    ("2026-01-01", "20260105", "2026-01-06", "2026-01-10"),
    ("2026-01-01", "2026-01-05", "20260106", "2026-01-10"),
    ("2026-01-01", "2026-01-05", "2026-01-06", "20260110")
])
def test_get_performance_trends_invalid_format(temp_db,
                                               previous_start_date,
                                               previous_end_date,
                                               current_start_date,
                                               current_end_date):
    initialize_database(temp_db)
    with pytest.raises(ValueError, match="Dates must use the YYYY-MM-DD format"):
        get_performance_trends(temp_db,
                               previous_start_date=previous_start_date,
                               previous_end_date=previous_end_date,
                               current_start_date=current_start_date,
                               current_end_date=current_end_date
                               )
