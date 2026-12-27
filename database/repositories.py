# Author: Etrykk
# Date: 12/27/2026
# Purpose: Load SQL queries & manage database operations

from config import QUERIES_PATH
from functools import lru_cache

def _store_query(all_queries, current_query, current_sql_lines):
    sql = "\n".join(current_sql_lines).strip()
    if not sql:
        raise ValueError(f"{current_query} query has no SQL statement.")
    all_queries[current_query] = sql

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