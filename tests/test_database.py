# Author: Etrykk
# Date: 12/15/2026
# Purpose: Test database connections, initialization, schema validation & transaction rollback

import pytest
import database.connection
import sqlite3
from database.connection import get_schema_version, has_user_tables, initialize_database, get_connection
from config import SCHEMA_VERSION

def test_initial_schema_version(temp_db):
    version = get_schema_version(temp_db)
    assert version == 0

def test_empty_database_has_no_tables(temp_db):
    tables = has_user_tables(temp_db)
    assert tables == False
    
def test_initialize_creates_tables(temp_db):
    initialize_database(temp_db)
    expected_names = {"topics", "questions", "attempts", "review_schedules"}
    query = r"""
    SELECT name 
    FROM sqlite_schema 
    WHERE type = 'table' AND name NOT LIKE 'sqlite\_%' 
    ESCAPE '\';
    """
    cursor = temp_db.execute(query)
    rows = cursor.fetchall()
    actual_names = {row[0] for row in rows}
    
    assert expected_names == actual_names
    
def test_initialize_creates_indexes(temp_db):
    initialize_database(temp_db)
    expected_names = {"idx_questions_topic_id", "idx_attempts_question_id", "idx_review_schedules_next_due_date"}
    query = r"""
    SELECT name 
    FROM sqlite_schema 
    WHERE type = 'index' AND name NOT LIKE 'sqlite\_%' 
    ESCAPE '\';
    """
    cursor = temp_db.execute(query)
    rows = cursor.fetchall()
    actual_names = {row[0] for row in rows}
    
    assert expected_names == actual_names
    
def test_initialize_sets_schema_version(temp_db):
    initialize_database(temp_db)
    temp_version = get_schema_version(temp_db)
    assert temp_version == SCHEMA_VERSION
    
def test_initialized_database_has_tables(temp_db):
    initialize_database(temp_db)
    has_tables = has_user_tables(temp_db)
    assert has_tables
    
def test_initialize_preserves_existing_data(temp_db):
    initialize_database(temp_db)
    topic = "test_topic"
    query = r"""
    INSERT INTO topics (name)
    VALUES (?)
    """
    temp_db.execute(query,(topic,))
    temp_db.commit()
    
    initialize_database(temp_db)
    query = r"""
    SELECT name
    FROM topics
    WHERE name = ?
    """
    cursor = temp_db.execute(query,(topic,))
    topic_check = cursor.fetchone()
    assert topic_check == (topic,)

def test_initialize_rejects_newer_schema_version(temp_db):
    newer_version = SCHEMA_VERSION + 1
    temp_db.execute(f"PRAGMA user_version = {newer_version};")

    with pytest.raises(RuntimeError):
        initialize_database(temp_db)

def test_initialize_rejects_unversioned_database_with_tables(temp_db):
    temp_db.execute("CREATE TABLE example (id INTEGER PRIMARY KEY);")
    with pytest.raises(RuntimeError):
        initialize_database(temp_db)

def test_initialize_rejects_outdated_schema_version(temp_db, monkeypatch):
    initialize_database(temp_db)
    newer_version = SCHEMA_VERSION + 1
    monkeypatch.setattr(database.connection, "SCHEMA_VERSION", newer_version)
    with pytest.raises(RuntimeError):
        initialize_database(temp_db)

def test_initialize_rolls_back_on_error(temp_db, tmp_path, monkeypatch):
    schema_sql = tmp_path / "broken_schema.sql"
    query = r"""
    CREATE TABLE example (id INTEGER PRIMARY KEY);
    INVALID SQL;
    """
    schema_sql.write_text(query, encoding="utf-8")
    monkeypatch.setattr(database.connection, "SCHEMA_PATH", schema_sql)
    
    with pytest.raises(sqlite3.OperationalError):
        initialize_database(temp_db)

    assert not has_user_tables(temp_db)
    assert get_schema_version(temp_db) == 0

def test_get_connection_enables_foreign_keys(tmp_path, monkeypatch):
    temp_db = tmp_path / "test.db"
    monkeypatch.setattr(database.connection, "DATABASE_PATH", temp_db)
    db_connection = get_connection()
    
    try:
        cursor = db_connection.execute("PRAGMA foreign_keys;")
        db_tuple = cursor.fetchone()
        assert db_tuple[0] == 1
        
    finally:
        db_connection.close()
        
        

    
            