# Schema Compatibility Report

## Immutable schema status

`database/schema.sql` remains unchanged. It must not be modified or executed
as a migration without resolution of the following conflicts.

## Blocking issues

### `results` table

The live database now has only the examination-aware definition:
`student_id`, `subject_id`, `examination_id`, and `marks`, with a unique
student-subject-examination constraint. `services/result_service.py` uses this
definition exclusively.

### Attendance

An additive `attendance` table is defined in
`database/extensions.sql`. It stores one attendance status per student per date.
The table references `students(student_id)` and does not alter existing data.

### Fees

Additive fee tables are defined in `database/extensions.sql`:
`fee_structures`, `student_fee_assessments`, and `fee_payments`.
They support fee definitions, student assessments, and payments without
modifying existing tables or records.

### Authentication

An additive `application_users` table is defined in
`database/extensions.sql`. Passwords are stored as PBKDF2-SHA256 salted hashes,
never as plaintext. The PostgreSQL `school_admin` login remains a database
credential, not an individual application identity.
