# Author: Etrykk
# Date: 12/26/2026
# Purpose: Load & apply sequential database migrations with transaction rollback

import sqlite3
from database.connection import  get_schema_version
from config import MIGRATIONS_DIR, SCHEMA_VERSION

def get_migration_path(version):
    file_name = f"{version:03d}.sql"
    migration = MIGRATIONS_DIR / file_name
    return migration
    
def load_migration(version):
    migration = get_migration_path(version)
    
    if not migration.is_file():
        raise FileNotFoundError(f"Migration version {migration.name} was not found. Check migrations directory.")
        
    version_info = migration.read_text(encoding="utf-8")
    return version_info
    
def apply_migration(db_connection, version):
    version_info = load_migration(version)
    try:
        db_connection.executescript("BEGIN;\n" + version_info)
        db_connection.execute(f"PRAGMA user_version={version};")
        db_connection.commit()
    except sqlite3.Error:
        if db_connection.in_transaction:
            db_connection.rollback()
        raise 
    
def run_migrations(db_connection):
    
    current_version = get_schema_version(db_connection)
    if current_version > SCHEMA_VERSION:
        raise RuntimeError(f"Current version {current_version} is newer than supported schema version {SCHEMA_VERSION}.")
    if current_version == 0:
        raise RuntimeError("Database must be initialized before running migrations.")
    if current_version == SCHEMA_VERSION:
        return current_version

    for version in range(current_version + 1, SCHEMA_VERSION + 1):
        apply_migration(db_connection, version)
        
    return get_schema_version(db_connection)
    