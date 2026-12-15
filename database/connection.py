# Author: Etrykk
# Date: 12/14/2026
# Purpose: The purpose of this file is to connect the schema file
# to Python so the data is usable

import sqlite3
from config import DATABASE_PATH, SCHEMA_PATH, SCHEMA_VERSION

def get_connection():
    db_connection = sqlite3.connect(DATABASE_PATH)
    db_connection.execute("PRAGMA foreign_keys = ON;")
    return db_connection

def get_schema_version(db_connection):
    cursor = db_connection.execute("PRAGMA user_version;")
    version_row = cursor.fetchone()
    schema_version = version_row[0]
    return schema_version

def has_user_tables(db_connection):
    query = r"""
    SELECT COUNT(*) 
    FROM sqlite_schema 
    WHERE type = 'table' AND name NOT LIKE 'sqlite\_%' 
    ESCAPE '\';
    """
    cursor = db_connection.execute(query)
    count_row = cursor.fetchone()
    table_count = count_row[0]
    has_table = table_count > 0
    return has_table

def initialize_database(db_connection):
    current_version = get_schema_version(db_connection)
    if current_version > SCHEMA_VERSION:
        raise RuntimeError(f"Database version {current_version} is newer than the supported version {SCHEMA_VERSION}.")
    if current_version == SCHEMA_VERSION:
        return current_version
    if current_version == 0 and has_user_tables(db_connection):
        raise RuntimeError("Database contains existing tables but has no assigned schema version.")
    if 0 < current_version < SCHEMA_VERSION:
        raise RuntimeError(f"Database schema version {current_version} is outdated and requires migration to version {SCHEMA_VERSION}.")
    
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    try:
        db_connection.executescript("BEGIN;\n" + schema_sql)
        db_connection.execute(f"PRAGMA user_version={SCHEMA_VERSION};")
        db_connection.commit()
    except sqlite3.Error:
        if db_connection.in_transaction:
            db_connection.rollback()
        raise 
        
    return SCHEMA_VERSION

    
    
    
    
    
        
    