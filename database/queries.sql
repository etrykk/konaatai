/*
Author: Etrykk
Date: 12/26/2026
Purpose: Define reusable SQL queries for managing topics, 
         questions, attempts & review schedules
*/

-- Topics

-- name: insert_topic
INSERT INTO topics (name)
VALUES (:name);

-- name: get_all_topics
SELECT topic_id, name
FROM topics
ORDER BY name ASC;

-- name: get_topic_by_id
SELECT topic_id, name
FROM topics
WHERE topic_id = :topic_id;

-- name: get_topic_by_name
SELECT topic_id, name
FROM topics
WHERE name = :name;

-- name: update_topic
UPDATE topics
SET name = :name
WHERE topic_id = :topic_id;

-- name: delete_topic
DELETE FROM topics
WHERE topic_id = :topic_id;

-- Questions

-- name: insert_question
INSERT INTO questions (
    topic_id,
    prompt,
    reference_answer
)
VALUES (
    :topic_id,
    :prompt,
    :reference_answer
);

-- name: get_questions_by_topic
SELECT question_id, topic_id, prompt, reference_answer
FROM questions
WHERE topic_id = :topic_id
AND is_active = 1
ORDER BY question_id ASC;

-- name: get_question_by_id
SELECT question_id, topic_id, prompt, reference_answer, is_active
FROM questions
WHERE question_id = :question_id;

-- name: update_question
UPDATE questions
SET topic_id = :topic_id,
    prompt = :prompt,
    reference_answer = :reference_answer
WHERE question_id = :question_id
AND is_active = 1;

-- name: deactivate_question
UPDATE questions
SET is_active = 0
WHERE question_id = :question_id
AND is_active = 1;

-- name: reactivate_question
UPDATE questions
SET is_active = 1
WHERE question_id = :question_id
AND is_active = 0;

-- name: get_archived_questions
SELECT question_id, topic_id, prompt, reference_answer
FROM questions
WHERE is_active = 0
ORDER BY question_id ASC;

-- Attempts

-- name: insert_attempt
INSERT INTO attempts (
    question_id,
    submitted_answer,
    confidence_level,
    correctness,
    response_time,
    next_due_date
)
VALUES (
    :question_id,
    :submitted_answer,
    :confidence_level,
    :correctness,
    :response_time,
    :next_due_date
);

-- name: get_attempt_by_id
SELECT question_id,
    submitted_answer,
    confidence_level,
    correctness,
    response_time,
    next_due_date,
    attempt_id,
    attempted_at
FROM attempts
WHERE attempt_id = :attempt_id;

-- name: get_attempts_by_question
SELECT question_id,
    submitted_answer,
    confidence_level,
    correctness,
    response_time,
    next_due_date,
    attempt_id,
    attempted_at
FROM attempts
WHERE question_id = :question_id
ORDER BY attempted_at DESC, attempt_id DESC;

-- name: get_recent_attempts
SELECT question_id,
    submitted_answer,
    confidence_level,
    correctness,
    response_time,
    next_due_date,
    attempt_id,
    attempted_at
FROM attempts
ORDER BY attempted_at DESC, attempt_id DESC
LIMIT :limit;

-- name: get_attempts_by_date_range
SELECT question_id,
    submitted_answer,
    confidence_level,
    correctness,
    response_time,
    next_due_date,
    attempt_id,
    attempted_at
FROM attempts
WHERE Date(attempted_at) BETWEEN :start_date AND :end_date
ORDER BY attempted_at DESC, attempt_id DESC;

-- Review Schedules

-- name: upsert_review_schedule
INSERT INTO review_schedules (
    question_id,
    next_due_date,
    review_interval,
    consecutive_correct
)
VALUES (
    :question_id,
    :next_due_date,
    :review_interval,
    :consecutive_correct
)
ON CONFLICT(question_id)
DO UPDATE SET
    next_due_date = excluded.next_due_date,
    review_interval = excluded.review_interval,
    consecutive_correct = excluded.consecutive_correct;
    
-- name: get_review_schedule
SELECT question_id, next_due_date, review_interval, consecutive_correct
FROM review_schedules
WHERE question_id = :question_id;

-- name: get_due_questions
SELECT q.question_id,
    q.topic_id,
    q.prompt,
    q.reference_answer,
    rs.next_due_date,
    rs.review_interval,
    rs.consecutive_correct
FROM questions AS q
INNER JOIN review_schedules AS rs
    ON q.question_id = rs.question_id
WHERE q.is_active = 1
AND rs.next_due_date <= :current_date
ORDER BY rs.next_due_date ASC, q.question_id ASC;

-- name: get_new_questions
SELECT q.question_id,
    q.topic_id,
    q.prompt,
    q.reference_answer
FROM questions AS q
LEFT JOIN attempts AS a
    ON q.question_id = a.question_id
WHERE q.is_active = 1
AND a.attempt_id is NULL
ORDER BY q.question_id ASC;

-- name: get_due_question_count
SELECT COUNT(*) AS due_count
FROM questions AS q
INNER JOIN review_schedules as rs
    ON q.question_id = rs.question_id
WHERE q.is_active = 1
AND next_due_date <= :current_date;

-- name: get_new_question_count
SELECT COUNT(*) AS new_count
FROM questions AS q
LEFT JOIN attempts as a
    ON q.question_id = a.question_id
WHERE q.is_active = 1
AND a.attempt_id IS NULL;

-- Analytics

-- name: get_overall_performance
SELECT
    COUNT(*) AS total_attempts,
    COALESCE(SUM(correctness), 0) AS correct_attempts,
    COALESCE(ROUND(AVG(correctness) * 100, 2), 0) AS accuracy_percentage,
    COALESCE(ROUND(AVG(confidence_level), 2), 0) AS avg_confidence,
    COALESCE(ROUND(AVG(response_time), 2), 0) AS avg_response_time
FROM attempts;

-- name: get_topic_performance
SELECT
    t.topic_id, t.name AS topic_name,
    COUNT(*) AS total_attempts,
    COALESCE(SUM(a.correctness), 0) AS correct_attempts,
    COALESCE(ROUND(AVG(a.correctness) * 100, 2), 0) AS accuracy_percentage,
    COALESCE(ROUND(AVG(a.confidence_level), 2), 0) AS avg_confidence,
    COALESCE(ROUND(AVG(a.response_time), 2), 0) AS avg_response_time
FROM topics AS t
INNER JOIN questions AS q
    ON q.topic_id = t.topic_id
INNER JOIN attempts AS a
    ON q.question_id = a.question_id
GROUP BY t.topic_id, t.name
ORDER BY accuracy_percentage ASC, topic_name ASC;

-- name: get_question_performance
SELECT
    q.question_id, t.name AS topic_name, q.prompt,
    COUNT(*) AS total_attempts,
    COALESCE(SUM(a.correctness), 0) AS correct_attempts,
    COALESCE(ROUND(AVG(a.correctness) * 100, 2), 0) AS accuracy_percentage,
    COALESCE(ROUND(AVG(a.confidence_level), 2), 0) AS avg_confidence,
    COALESCE(ROUND(AVG(a.response_time), 2), 0) AS avg_response_time
FROM questions AS q
INNER JOIN topics AS t
    ON q.topic_id = t.topic_id
INNER JOIN attempts AS a
    ON q.question_id = a.question_id
WHERE is_active = 1
GROUP BY q.question_id, t.name, q.prompt
HAVING COUNT(*) >= :min_attempts
ORDER BY accuracy_percentage ASC, total_attempts DESC;

-- name: get_high_confidence_mistakes
SELECT
    a.attempt_id, q.question_id, t.name AS topic_name, q.prompt,
    a.submitted_answer, q.reference_answer, a.confidence_level, a.attempted_at
FROM attempts AS a
INNER JOIN questions AS q
    ON q.question_id = a.question_id
INNER JOIN topics AS t
    ON q.topic_id = t.topic_id
WHERE a.correctness = 0
AND confidence_level >= :confidence_threshold
AND is_active = 1
ORDER BY confidence_level DESC, attempted_at DESC;

-- name: get_confidence_accuracy
SELECT
    CASE
        WHEN confidence_level >= :high_threshold THEN 'High'
        WHEN confidence_level >= :medium_threshold THEN 'Medium'
        ELSE 'Low'
    END AS confidence_group,
    COUNT(*) AS total_attempts,
    COALESCE(SUM(a.correctness), 0) AS correct_attempts,
    COALESCE(ROUND(AVG(a.correctness) * 100, 2), 0) AS accuracy_percentage,
    COALESCE(ROUND(AVG(a.confidence_level), 2), 0) AS avg_confidence
FROM attempts AS a
GROUP BY confidence_group
ORDER BY avg_confidence DESC;

-- name: get_daily_performance
SELECT DATE(attempted_at) AS study_date,
    COUNT(*) AS total_attempts,
    COALESCE(SUM(a.correctness), 0) AS correct_attempts,
    COALESCE(ROUND(AVG(a.correctness) * 100, 2), 0) AS accuracy_percentage,
    COALESCE(ROUND(AVG(a.confidence_level), 2), 0) AS avg_confidence,
    COALESCE(ROUND(AVG(a.response_time), 2), 0) AS avg_response_time
FROM attempts AS a
WHERE DATE(a.attempted_at) BETWEEN :start_date AND :end_date
GROUP BY DATE(attempted_at)
ORDER BY study_date ASC;

-- name: get_topic_progress
SELECT t.topic_id, t.name AS topic_name,
COUNT(DISTINCT q.question_id) AS total_questions,
COUNT(DISTINCT a.question_id) AS attempted_questions,
COUNT(DISTINCT q.question_id) - COUNT(DISTINCT a.question_id)
AS unattempted_questions
FROM topics AS t

LEFT JOIN questions AS q
    ON t.topic_id = q.topic_id
    AND is_active = 1
LEFT JOIN attempts AS a
    ON q.question_id = a.question_id
GROUP BY t.topic_id, t.name
ORDER BY t.name ASC;

-- name: get_performance_trends
WITH previous_period AS (
    SELECT
            COUNT(*) AS total_attempts,
            AVG(a.correctness) * 100 AS accuracy_percentage,
            AVG(a.confidence_level) AS avg_confidence,
            AVG(a.response_time) AS avg_response_time
    FROM attempts AS a
    WHERE Date(attempted_at) BETWEEN :previous_start_date AND :previous_end_date
),
current_period AS (
    SELECT
            COUNT(*) AS total_attempts,
            AVG(a.correctness) * 100 AS accuracy_percentage,
            AVG(a.confidence_level) AS avg_confidence,
            AVG(a.response_time) AS avg_response_time
    FROM attempts AS a
    WHERE Date(attempted_at) BETWEEN :current_start_date AND :current_end_date
)
SELECT
    p.total_attempts AS previous_total_attempts,
    c.total_attempts AS current_total_attempts,
    c.total_attempts - p.total_attempts AS attempts_change,

    ROUND(p.accuracy_percentage, 2) AS previous_accuracy_percentage,
    ROUND(c.accuracy_percentage, 2) AS current_accuracy_percentage,
    ROUND(c.accuracy_percentage - p.accuracy_percentage, 2)
    AS accuracy_percentage_change,

    ROUND(p.avg_confidence, 2) AS previous_avg_confidence,
    ROUND(c.avg_confidence, 2) AS current_avg_confidence,
    ROUND(c.avg_confidence - p.avg_confidence, 2)
    AS avg_confidence_change,

    ROUND(p.avg_response_time, 2) AS previous_avg_response_time,
    ROUND(c.avg_response_time, 2) AS current_avg_response_time,
    ROUND(c.avg_response_time - p.avg_response_time, 2)
    AS avg_response_time_change

FROM previous_period AS p
CROSS JOIN current_period AS c;

