/*
Author: Etrykk
Date: 12/26/2026
Purpose: Add active status to questions
        to support archiving & preserve historical data
*/

ALTER TABLE questions
ADD column is_active
    INTEGER
    NOT NULL 
    DEFAULT 1 
    CHECK(is_active IN (0, 1));