# Kenyan Secondary School Management System

A Python CLI application using PostgreSQL and direct Psycopg 3 SQL access.

## Setup

1. Create and activate `.venv`.
2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Configure `.env` with:

   ```text
   DB_HOST=
   DB_PORT=
   DB_NAME=
   DB_USER=
   DB_PASSWORD=
   ```

4. Apply the additive tables:

   ```powershell
   psql -d secondary_school_db -f database/extensions.sql
   ```

5. Start the application:

   ```powershell
   python main.py
   ```

## Schema boundaries

Existing tables in `database/schema.sql` are authoritative and are not modified
by the application. `database/extensions.sql` adds only:

- `attendance`
- `fee_structures`
- `student_fee_assessments`
- `fee_payments`
- `application_users`

The live `results` table uses `student_id`, `subject_id`, `examination_id`,
`marks`, and `recorded_at`. The application implements this examination-aware
definition without modifying it. See `SCHEMA_COMPATIBILITY.md`.
