# Author: Etrykk
# Date: 12/27/2026
# Purpose: Test SQL query loading, validation, caching & repository operations

import pytest
import database.repositories
import sqlite3
from database.repositories import (load_queries, get_query, insert_topic,
                                  get_all_topics, get_topic_by_id, get_topic_by_name,
                                  update_topic, delete_topic)
from textwrap import dedent
from database.connection import initialize_database


@pytest.fixture(autouse=True)
def clear_query_cache():
    load_queries.cache_clear()
    yield
    load_queries.cache_clear()
    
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
