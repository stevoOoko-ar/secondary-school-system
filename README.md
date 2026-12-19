# Kenyan Secondary School Management System

A Python CLI and browser application using PostgreSQL and direct Psycopg 3 SQL access.

## Setup

1. Create and activate `.venv`.
2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

   Copy `.env.example` to `.env` and replace placeholder values.

3. Configure `.env` with:

   ```text
   DB_HOST=
   DB_PORT=
   DB_NAME=
   DB_USER=
   DB_PASSWORD=
   SCHOOL_NAME=
   SCHOOL_TSC_NUMBER=
   ```

4. Back up the database, then apply the additive academic extensions. This
   migration preserves records, adds fields/tables, and changes enrollment
   uniqueness from one record per student/year to one per student/year/term:

   ```powershell
   psql -d secondary_school_db -f database/extensions.sql
   psql -d secondary_school_db -f database/student_identity.sql
   psql -d secondary_school_db -f database/guardian_communication.sql
   psql -d secondary_school_db -f database/examination_notifications.sql
   psql -d secondary_school_db -f database/staff_compliance.sql
   psql -d secondary_school_db -f database/fee_structure.sql
   psql -d secondary_school_db -f database/stage_7_emis_reporting.sql
   ```

5. Start the application:

   ```powershell
   python main.py
   ```

## Browser frontend

The HTML/CSS/JavaScript frontend uses the same PostgreSQL database and service
validation as the CLI. After configuring the database and applying the schema
extensions, create an application login and start the local web server:

```powershell
python -m web.create_user
python -m web.api_server
```

Open `http://127.0.0.1:8000` and sign in with that account. The web server binds
to loopback by default and keeps sign-in tokens in memory until eight hours of
inactivity.

The browser UI is served by this server; do not open `frontend/index.html`
directly. `python main.py` continues to start the CLI application.

## Webhooks and local callback testing

The server accepts JSON webhook callbacks without requiring a browser session at:

- `/api/webhooks`
- `/api/webhooks/incoming`
- `/api/webhooks/mpesa`
- `/api/webhooks/daraja`

For local development, start the application and expose it with ngrok:

```powershell
python -m web.api_server
ngrok http 8000
```

Use the HTTPS forwarding URL printed by ngrok plus a callback path, for example
`https://<ngrok-subdomain>.ngrok-free.app/api/webhooks/mpesa`, when configuring
an integration. Set `WEBHOOK_SECRET` in `.env` to require an
`X-Webhook-Secret` header or `Authorization: Bearer <secret>` header. Providers
that do not support custom authentication are still acknowledged at the endpoint;
the secret should therefore be omitted only for testing or when the provider
does not need it.

## Schema boundaries

`database/schema.sql` remains the base schema. `database/extensions.sql` is the
rerunnable upgrade script and adds or extends:

- student contact details
- `attendance`
- term-aware `enrollments`
- `teacher_qualifications`
- `class_subjects` and `class_teacher_assignments`
- `result_components`
- `grading_scales`
- `academic_years`
- `fee_structures`
- `student_fee_assessments`
- `fee_payments`
- `application_users`

`database/student_identity.sql` adds the student national ID, KEMIS number,
boarding status, blood group, and home county/subcounty fields. Existing
students receive a `Day` boarding status; national IDs and KEMIS numbers remain
nullable so records without those identifiers can be retained.

`database/guardian_communication.sql` adds a communication preference to each
student-guardian link. Existing links default to `SMS`; new links can choose
`SMS`, `Email`, or `Both`. Guardian phone numbers and optional email addresses
are captured at guardian registration.

`database/examination_notifications.sql` adds an explicit per-student guardian
opt-in for examination result notifications. Existing links remain opted out.
Configure `AFRICASTALKING_USERNAME`, `AFRICASTALKING_API_KEY`, and the `SMTP_*`
settings in `.env` to enable delivery. SMS uses the summary, while opted-in
email recipients receive the subject-by-subject PDF report. Set the SMS
environment to `sandbox` to test without production delivery. In the browser,
open **Reports**, select a student and examination under **Student term report
& result delivery**, then choose **Send results to guardians** and confirm.
Enable each guardian's consent under **Students → Contacts** first. Existing
guardian links are opted out until an administrator records explicit permission.

`database/staff_compliance.sql` adds TSC numbers and primary qualifications
for teachers, weekly periods on subject allocations, and the form-teacher
indicator on class teacher assignments. New teacher registrations require a
TSC number and qualification; existing teacher records remain valid.

`database/fee_structure.sql` adds term-specific boarder/day rates, bursary
details, M-Pesa receipt numbers, and timestamped payments. It also creates the
academic-year reference table used by fee structures. Assessments select the
appropriate rate from each student's boarding status unless a manual amount
is supplied; bursaries reduce the payable balance. The fees page reports each
student's balance grouped by academic year and term.

`database/examination_grading.sql` adds examination types, named grading
scales, KCSE grade ranges, and calculated result aggregate/division/position
fields. Apply it after `database/extensions.sql`. KCSE predictions use the
best seven subject grades on an 8-to-0 points scale; division cutoffs are I
(49+), II (42+), III (35+), IV (28+), and E (below 28). A division remains
pending until seven subject results have been entered.

`database/attendance_conduct.sql` adds optional absence reasons, academic
year/term tags for new attendance entries, and term conduct grades. Apply it
after `database/extensions.sql`. Older attendance records retain null term tags
because their term cannot be inferred reliably; term reports include records
tagged when entered or updated.

`database/stage_7_emis_reporting.sql` creates read-only views for EMIS Form A
counts and the current Form 4 KCSE candidate list. Apply it after the student
identity, staff compliance, and academic extensions. It creates no tables.
Set `SCHOOL_NAME` and `SCHOOL_TSC_NUMBER` in `.env` for complete school
identification in exports. The EMIS export reports currently active teachers,
active students with their latest enrollment for the selected year, boarding
counts, and average class size; infrastructure details are blank until those
fields are recorded by the system.

The Reports page leads with student-and-examination result exports and
opt-in-checked guardian delivery. Other CSV exports are grouped by report type;
student status and class enrollment share a filterable breakdown, and year
summary figures compare enrollment with the previous year. A database status
chip shows save progress and the timestamp of the last successful change.

The existing examination-aware `results` table is extended with saved grade
and remark fields; individual CA, test, and exam components are stored
separately. Existing results without components remain valid. Attendance rates
are calculated from recorded attendance days (excluding excused days from the
rate denominator). See `SCHEMA_COMPATIBILITY.md` for migration details.
