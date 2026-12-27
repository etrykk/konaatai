# Author: Etrykk
# Date: 12/27/2026
# Purpose: Test SQL query loading, validation, caching & repository operations

import pytest
import database.repositories
from database.repositories import load_queries, get_query
from textwrap import dedent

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


