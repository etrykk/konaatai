# konaatai

An open-source desktop app for personal study & adaptive review.

## Feature outline

- Questions & reference answers organized by topic
- Self-graded attempts with confidence levels & response times
- Review intervals based on consecutive correct answers
- Accuracy by topic & mistakes made with high confidence

## Current status

The SQLite schema, connection & initialization code are in place. The migration code applies SQL scripts in order. If a script fails, it rolls back that migration and keeps earlier updates.

The study interface, scheduling logic & analytics are still at the design stage.

## Database tests

Run the tests from the project root with pytest installed.

```bash
python -m pytest tests/test_database.py tests/test_migrations.py
```

The tests use temporary databases & files and leave `data/konaatai.db` untouched.
