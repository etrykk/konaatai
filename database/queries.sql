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
WHERE question_id = :question_id;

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


-- Review Schedules


-- Analytics