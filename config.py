# Author: Etrykk
# Date: 12/14/2026
# Purpose: Define application constants, file paths & initialize required directories

from pathlib import Path

APP_NAME = "konaatai"
APP_VERSION = "0.1.0"
SCHEMA_VERSION = 2

# Base directory & db file
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATABASE_PATH = DATA_DIR / "konaatai.db"

# Database dir & schema file
DATABASE_DIR = BASE_DIR / "database"
SCHEMA_PATH = DATABASE_DIR / "schema.sql"

# Query dir
QUERIES_PATH = DATABASE_DIR / "queries.sql"

# Migration dir
MIGRATIONS_DIR = DATABASE_DIR / "migrations"

# Other important directories
LOGS_DIR = BASE_DIR / "logs"
MODELS_DIR = BASE_DIR / "models"
ASSETS_DIR = BASE_DIR / "assets"

# Constants
CONFIDENCE_THRESHOLD = 80
MEDIUM_CONFIDENCE_THRESHOLD = 50
DEFAULT_REVIEW_INTERVALS = (1, 3, 7)
DEFAULT_NEW_QUESTION_PERCENTAGE = 20

def initialize_directories():
    needed_dir = (DATA_DIR, LOGS_DIR, MODELS_DIR)    
    for f_dir in needed_dir:
        f_dir.mkdir(parents=True, exist_ok=True)
        