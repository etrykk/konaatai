# Author: Etrykk
# Date: 12/26/2026
# Purpose: Test migration loading, sequential upgrades, error handling & rollback

import pytest
import database.migrations
import sqlite3
from config import MIGRATIONS_DIR, SCHEMA_VERSION
from database.connection import get_schema_version, has_user_tables
from database.migrations import get_migration_path, load_migration, apply_migration, run_migrations

@pytest.mark.parametrize("version, expected_filename", [
    (1, "001.sql"),
    (2, "002.sql"),
    (100, "100.sql"),
    (66, "066.sql")
    ])

def test_get_migration_path(version, expected_filename):
    expected_path = MIGRATIONS_DIR / expected_filename
    actual_path = get_migration_path(version)
    
    assert expected_path == actual_path
    
def test_load_migration(tmp_path, monkeypatch):
    monkeypatch.setattr(database.migrations, "MIGRATIONS_DIR", tmp_path)
    temp_file = tmp_path / "002.sql"
    valid_statement = "CREATE TABLE example (id INTEGER PRIMARY KEY);"
    temp_file.write_text(valid_statement, encoding="utf-8")
    actual_migration = load_migration(2)
    assert valid_statement == actual_migration
    
def test_load_missing_migrations(tmp_path, monkeypatch):
    monkeypatch.setattr(database.migrations, "MIGRATIONS_DIR", tmp_path)
    with pytest.raises(FileNotFoundError):
        load_migration(2)

def test_apply_migration(temp_db, tmp_path, monkeypatch):
    temp_db.execute("PRAGMA user_version = 1;")
    monkeypatch.setattr(database.migrations, "MIGRATIONS_DIR", tmp_path)
    temp_file = tmp_path / "002.sql"
    valid_statement = "CREATE TABLE example (id INTEGER PRIMARY KEY);"
    temp_file.write_text(valid_statement, encoding="utf-8")
    apply_migration(temp_db, 2)
    
    query = r"""
    SELECT name FROM sqlite_schema
    WHERE type = 'table'
    AND name = 'example'
    """
    cursor = temp_db.execute(query)
    check_table = cursor.fetchone()

    assert check_table == ("example",)
    assert get_schema_version(temp_db) == 2

def test_apply_migration_rolls_back_on_error(temp_db, tmp_path, monkeypatch):
    temp_db.execute("PRAGMA user_version = 1;")
    monkeypatch.setattr(database.migrations, "MIGRATIONS_DIR", tmp_path)
    temp_file = tmp_path / "002.sql"

    broken_statement = r"""
    CREATE TABLE example (id INTEGER PRIMARY KEY);
    INVALID SQL;
    """
    temp_file.write_text(broken_statement, encoding="utf-8")

    with pytest.raises(sqlite3.OperationalError):
        apply_migration(temp_db, 2)
    
    assert not has_user_tables(temp_db)
    assert get_schema_version(temp_db) == 1

def test_run_migrations(temp_db, tmp_path, monkeypatch):
    temp_db.execute("PRAGMA user_version = 1;")
    monkeypatch.setattr(database.migrations, "SCHEMA_VERSION", 3)
    monkeypatch.setattr(database.migrations, "MIGRATIONS_DIR", tmp_path)
    
    temp_file = tmp_path / "002.sql"
    valid_statement = "CREATE TABLE example (id INTEGER PRIMARY KEY);"
    temp_file.write_text(valid_statement, encoding="utf-8")
    
    temp_file_two = tmp_path / "003.sql"
    valid_statement = "ALTER TABLE example ADD COLUMN name TEXT;"
    temp_file_two.write_text(valid_statement, encoding="utf-8")
    
    final_version = run_migrations(temp_db)
    
    query = r"""
    PRAGMA table_info(example);
    """
    cursor = temp_db.execute(query)
    rows = cursor.fetchall()
    actual_names = {row[1] for row in rows}
    
    assert 'name' in actual_names
    assert get_schema_version(temp_db) == 3
    assert final_version == 3
    
def test_run_migrations_rejects_newer_version(temp_db):
    newer_version = SCHEMA_VERSION + 1
    temp_db.execute(f"PRAGMA user_version = {newer_version};")
    
    with pytest.raises(RuntimeError):
        run_migrations(temp_db)
    assert get_schema_version(temp_db) == newer_version

def test_run_migrations_rejects_uninitialized_database(temp_db):
    with pytest.raises(RuntimeError):
        run_migrations(temp_db)
    assert get_schema_version(temp_db) == 0
    assert not has_user_tables(temp_db)
    
def test_run_migrations_current_version(temp_db):
    temp_db.execute(f"PRAGMA user_version = {SCHEMA_VERSION};")
    migrate_val = run_migrations(temp_db)
    assert migrate_val == SCHEMA_VERSION
    assert get_schema_version(temp_db) == SCHEMA_VERSION    
    
def test_run_migrations_stops_on_error(temp_db, tmp_path, monkeypatch):
    temp_db.execute("PRAGMA user_version = 1;")
    monkeypatch.setattr(database.migrations, "MIGRATIONS_DIR", tmp_path)
    monkeypatch.setattr(database.migrations, "SCHEMA_VERSION", 4)    
    
    file_two_check = tmp_path / '002.sql'
    valid_statement = "CREATE TABLE example (id INTEGER PRIMARY KEY);"
    file_two_check.write_text(valid_statement, encoding="utf-8")
    
    file_three_check = tmp_path / '003.sql'
    broken_statement = r"""
    ALTER TABLE example ADD COLUMN name TEXT;
    INVALID SQL;
    """
    file_three_check.write_text(broken_statement, encoding="utf-8")

    file_four_check = tmp_path / '004.sql'
    valid_statement = "CREATE TABLE another_example (id INTEGER PRIMARY KEY);"
    file_four_check.write_text(valid_statement, encoding="utf-8")

    with pytest.raises(sqlite3.OperationalError):
        run_migrations(temp_db)
        
    query_check_table= r"""
    SELECT name FROM sqlite_schema WHERE type = 'table';
    """
    
    query_check_rows = r"""
    PRAGMA table_info(example);
    """
    cursor = temp_db.execute(query_check_table)
    rows = cursor.fetchall()
    table_names = {row[0] for row in rows}
    
    cursor = temp_db.execute(query_check_rows)
    rows = cursor.fetchall()
    column_names = {row[1] for row in rows}

    assert get_schema_version(temp_db) == 2
    assert 'example' in table_names
    assert 'name' not in column_names
    assert 'another_example' not in table_names





