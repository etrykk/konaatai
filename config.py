# Author: Etrykk
# Date: 12/14/2026
# Purpose: The purpose of this file is to set up the filepaths and directories
# To the main SQLite database & establish constants for training data

from pathlib import Path

APP_NAME = "konaatai"
APP_VERSION = "0.1.0"

# Database directory
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATABASE_PATH = DATA_DIR / "konaatai.db"

# Other important directories
LOGS_DIR = BASE_DIR / "logs"
MODELS_DIR = BASE_DIR / "models"
ASSETS_DIR = BASE_DIR / "assets"

# Constants
CONFIDENCE_THRESHOLD = 80
DEFAULT_REVIEW_INTERVALS = (1, 3, 7)

# File set up
def initialize_directories():
    needed_dir = (DATA_DIR, LOGS_DIR, MODELS_DIR)
    
    for f_dir in needed_dir:
        f_dir.mkdir(parents=True, exist_ok=True)
        