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
                                  reactivate_question, get_archived_questions)
from textwrap import dedent
from database.connection import initialize_database

# Edit: all topic variable names are randomly chosen from the
# and don't have any meaning outside of that, through the testing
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

