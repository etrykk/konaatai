/*
Author: Etrykk
Date: 12/14/2026
Purpose: Define database tables, relationships, constraints & indexes
*/

-- Database Schema

CREATE TABLE IF NOT EXISTS topics(
    topic_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
    CHECK(LENGTH(TRIM(name, CHAR(9) || CHAR(10) || CHAR(13) || CHAR(32))) > 0)
) STRICT;

CREATE TABLE IF NOT EXISTS questions(
    question_id INTEGER PRIMARY KEY,
    topic_id INTEGER NOT NULL,
    prompt TEXT NOT NULL
    CHECK(LENGTH(TRIM(prompt, CHAR(9) || CHAR(10) || CHAR(13) || CHAR(32))) > 0),
    reference_answer TEXT NOT NULL
    CHECK(LENGTH(TRIM(reference_answer, CHAR(9) || CHAR(10) || CHAR(13) || CHAR(32))) > 0),
    is_active INTEGER NOT NULL DEFAULT 1
    CHECK(is_active IN (0, 1)),
    FOREIGN KEY (topic_id) REFERENCES topics(topic_id)
) STRICT;

CREATE TABLE IF NOT EXISTS attempts(
    attempt_id INTEGER PRIMARY KEY,
    question_id INTEGER NOT NULL,
    submitted_answer TEXT NOT NULL
    CHECK(LENGTH(TRIM(submitted_answer, CHAR(9) || CHAR(10) || CHAR(13) || CHAR(32))) > 0),
    confidence_level INTEGER NOT NULL
    CHECK(confidence_level BETWEEN 0 AND 100),
    correctness INTEGER NOT NULL
    CHECK(correctness IN (0, 1)),
    -- Response time in seconds
    response_time REAL NOT NULL
    CHECK(response_time >= 0),
    attempted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    CHECK(DATETIME(attempted_at, '+0 seconds') IS NOT NULL AND DATETIME(attempted_at, '+0 seconds') = attempted_at),
    next_due_date TEXT NOT NULL
    CHECK(DATE(next_due_date, '+0 days') IS NOT NULL AND DATE(next_due_date, '+0 days') = next_due_date),
    FOREIGN KEY (question_id) REFERENCES questions(question_id)
) STRICT;

CREATE TABLE IF NOT EXISTS review_schedules(
    question_id INTEGER PRIMARY KEY NOT NULL,
    next_due_date TEXT NOT NULL
    CHECK(DATE(next_due_date, '+0 days') IS NOT NULL AND DATE(next_due_date, '+0 days') = next_due_date),
    review_interval INTEGER NOT NULL
    CHECK(review_interval > 0),
    consecutive_correct INTEGER NOT NULL
    CHECK(consecutive_correct >= 0) DEFAULT 0,
    FOREIGN KEY (question_id) REFERENCES questions(question_id)
) STRICT;


-- Indexes

CREATE INDEX IF NOT EXISTS idx_questions_topic_id
ON questions(topic_id);

CREATE INDEX IF NOT EXISTS idx_attempts_question_id
ON attempts(question_id);

CREATE INDEX IF NOT EXISTS idx_review_schedules_next_due_date
ON review_schedules(next_due_date);