/*
Author: Etrykk
Date: 12/14/2026
Purpose: Schema config for konaatai
*/

-- Database Schema

CREATE TABLE IF NOT EXISTS topics(
    topic_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE CHECK(LENGTH(TRIM(name)) > 0)
);

CREATE TABLE IF NOT EXISTS questions(
    question_id INTEGER PRIMARY KEY,
    topic_id INTEGER NOT NULL,
    prompt TEXT NOT NULL CHECK(LENGTH(TRIM(prompt)) > 0),
    reference_answer TEXT NOT NULL CHECK(LENGTH(TRIM(reference_answer)) > 0),
    FOREIGN KEY (topic_id) REFERENCES topics(topic_id)
);

CREATE TABLE IF NOT EXISTS attempts(
    attempt_id INTEGER PRIMARY KEY,
    question_id INTEGER NOT NULL,
    submitted_answer TEXT NOT NULL CHECK(LENGTH(TRIM(submitted_answer)) > 0),
    confidence_level INTEGER NOT NULL CHECK(confidence_level BETWEEN 0 AND 100),
    -- FIXME: needs to be fixed to not accept floats
    correctness INTEGER NOT NULL CHECK(correctness IN (0, 1)),
    response_time REAL NOT NULL CHECK(response_time >= 0),
    -- FIXME: accepts text :<
    attempted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    next_due_date TEXT NOT NULL,
    -- FIXME: allows empty string
    FOREIGN KEY (question_id) REFERENCES questions(question_id)
);

CREATE TABLE IF NOT EXISTS review_schedules(
    question_id INTEGER PRIMARY KEY NOT NULL,
    next_due_date TEXT NOT NULL,
    review_interval INTEGER NOT NULL CHECK(review_interval > 0),
    consecutive_correct INTEGER NOT NULL CHECK(consecutive_correct >= 0) DEFAULT 0,
    FOREIGN KEY (question_id) REFERENCES questions(question_id)
);

/*
TODO:
Need to go through database schema and fix some potential issues.
Not complete, but functional for now. Need to fix before py
db connection. 
*/

-- Indexes

CREATE INDEX IF NOT EXISTS idx_questions_topic_id
ON questions(topic_id);

CREATE INDEX IF NOT EXISTS idx_attempts_question_id
ON attempts(question_id);

CREATE INDEX IF NOT EXISTS idx_review_schedules_next_due_date
ON review_schedules(next_due_date);