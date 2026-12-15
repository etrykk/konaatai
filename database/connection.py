# Author: Etrykk
# Date: 12/14/2026
# Purpose: The purpose of this file is to connect the schema file
# to Python so the data is usable

import sqlite3
from config import DATABASE_PATH

def get_connection():
    db_connection = sqlite3.connect(DATABASE_PATH)
    db_connection.execute("PRAGMA foreign_keys = ON;")
    return db_connection


