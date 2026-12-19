# Secondary School Management System (SSMS)

## Overview

SSMS is a Python application for managing day-to-day academic and administrative
records for a secondary school. It provides two interfaces—a numbered
command-line application and a browser-based application—backed by the same
PostgreSQL database and service logic.

## Functionality

### Student and family records

- Register students with admission number, name, date of birth, gender, and
  optional contact details.
- Search and list student records, update details, and change student status.
- Store student profile notes, including medical notes.
- Register guardians, find guardians, and link them to students with a
  relationship and primary-contact indicator.

### Staff, classes, subjects, and enrollment

- Register teachers with a TSC number and primary qualification, list staff,
  record additional qualifications, and set teaching status.
- Create classes using form levels 1–4 and stream names.
- Register subjects and manage teacher-to-subject assignments.
- Assign form teachers to classes and subject teachers to classes for a
  specific academic year and term, including weekly periods. Subject
  assignments are checked against recorded qualifications.
- Enroll students into classes by academic year and term, review enrollment
  history, and transfer an enrollment to another class.

### Attendance

- Record attendance for a student or an entire class sheet.
- Track daily attendance or numbered periods. Period `0` represents daily
  attendance.
- Use the statuses Present, Absent, Late, and Excused.
- Review attendance for a date, produce monthly class reports, and calculate
  an individual student's attendance rate over an optional date range.
- Attendance rates treat Present and Late as attended and exclude Excused
  records from the rate denominator. Reports use recorded attendance; they do
  not infer days when attendance was not entered.

### Examinations, results, and grading

- Schedule examinations by name, academic year, term, and date range.
- Record examination results either as an overall mark or as assessment
  components, such as continuous assessment (CA), tests, and an examination.
- Update results and component scores, and review examination performance.
- Configure grading scales with score ranges, grades, and remarks. Component
  totals are aggregated as a percentage and matched to the configured scale.

### Fees

- Create term-specific fee structures with separate boarder and day/commuter
  rates.
- Assess fees using the student's boarding status, apply bursaries, and record
  sponsor details.
- Record payments against assessments, including payment method, reference,
  M-Pesa receipt number, and payment timestamp.
- Review student balances by academic year and term, along with payment
  history, in the fees page.

### Reports and overview

- View student totals and counts by status or gender.
- Review class enrollment statistics and summaries by academic year.
- The browser overview also displays active student and teacher counts,
  enrollment by form level, today's recorded attendance, and recent payments.
- Export the student list as CSV from the browser reports page.

## Interfaces

### Command line

Start the CLI with:

```powershell
python main.py
```

The main menu provides entry points for student, guardian, teacher, class,
enrollment, subject, allocation, attendance, examination, results, fees, and
reporting workflows, plus a database status check.

### Browser application

Create a browser login and start the local web server:

```powershell
python -m web.create_user
python -m web.api_server
```

Open `http://127.0.0.1:8000` and sign in. The server serves the frontend and
its API; do not open `frontend/index.html` directly. Protected API requests
require an authenticated bearer token.

## Data and setup

The application uses PostgreSQL through Psycopg 3. Database connection
settings are read from `.env` (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and
`DB_PASSWORD`).

For a new database, use `database/schema.sql` as the base schema. For an
existing database, back it up and apply `database/extensions.sql`,
`database/student_identity.sql`, `database/guardian_communication.sql`, and
`database/staff_compliance.sql`, and `database/fee_structure.sql` before using
the current academic and browser features. See
[SCHEMA_COMPATIBILITY.md](./SCHEMA_COMPATIBILITY.md) for upgrade details.

The browser server binds to loopback (`127.0.0.1`) by default. Login sessions
are held in memory and expire after eight hours of inactivity; restarting the
server clears active sessions.

## Project structure

- `cli/` — numbered command-line menus
- `web/` — browser server, API, and application-user creation
- `frontend/` — browser interface assets and JavaScript
- `services/` — shared validation and database operations
- `database/` — base schema and additive schema extensions
- `tests/` — automated unit and integration tests
