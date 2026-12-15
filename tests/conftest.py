#Author: Etrykk
#Date: 12/15/2026
#Purpose: Create tempdb and test

import sqlite3
import pytest

@pytest.fixture
def temp_db():
    db_connection = sqlite3.connect(":memory:")
    try:
        db_connection.execute("PRAGMA foreign_keys = ON;")
        yield db_connection
    finally:  
        db_connection.close()
