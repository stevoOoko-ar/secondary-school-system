# Schema and migration notes

`database/schema.sql` defines the base tables. Apply
`database/extensions.sql` to an existing database; it is designed to be
rerunnable and preserves existing student, enrollment, attendance, and result
records.

Apply `database/staff_compliance.sql` after `database/extensions.sql` to add
teacher TSC numbers and qualifications, weekly periods on subject allocations,
and the form-teacher indicator. Existing teachers retain null TSC numbers and
qualifications; new teacher registrations require both values.

Apply `database/fee_structure.sql` after `database/extensions.sql` to add the
academic-year reference table, term-specific fee structure fields, bursary
details, M-Pesa receipts, and timestamped payment dates. Existing fee amounts
are copied into both boarder and day rates, and existing payment dates are
preserved at midnight UTC during the date-to-timestamp conversion.

Apply `database/student_identity.sql` after the extensions to add national ID,
KEMIS number, boarding status, blood group, and home county/subcounty. Existing
students receive the default boarding status `Day`. National IDs and KEMIS
numbers are nullable and unique when supplied; the existing base schema already
defines gender.

Apply `database/examination_grading.sql` after the extensions to add supported
exam types, named grading scales, the KCSE 8-point scale, result aggregates,
divisions, and class/form positions. Existing examinations default to
`Term-End`; existing grading rules remain in the `Default` scale.

Apply `database/attendance_conduct.sql` after the extensions to add optional
absence reasons, academic-year/term tags for attendance, and term conduct
grades. Existing attendance remains intact and its term tags stay null because
the migration cannot infer which term each historical date belongs to.

The extensions and feature-specific migrations:

- Adds optional address, phone, and email fields to students.
- Adds enrollment term and replaces the student/year uniqueness rule with
  student/year/term uniqueness. Existing enrollments are assigned term 1.
- Adds class and period fields to attendance. Historical rows keep a null class
  when their class cannot be determined; new attendance service operations
  require a class.
- Adds optional absence reasons and academic-year/term tags to attendance.
  Term reports use tagged daily records; historical records remain unclassified.
- Adds one conduct grade per student, academic year, and term. Conduct grades
  require a matching enrollment with a form-teacher assignment.
- Adds teacher qualifications, class-subject-teacher offerings, and class
  teacher assignments by year and term. Class-subject offerings require an
  existing teacher-subject assignment.
- Checks a teacher's primary or recorded qualification before assigning a
  subject. Physics, Chemistry, and Biology accept a qualification containing
  the subject name or "Science".
- Stores weekly periods on class-subject allocations and marks class-teacher
  assignments as form-teacher assignments.
- Adds result components for CA, tests, and exams, plus saved grade and remark
  fields. Existing overall marks remain valid.
- Adds an editable grading scale and seeds a generic default scale. Schools
  should review and customize the ranges and remarks to their approved policy.
- Adds the KCSE-specific grading scale and computes best-seven grade-point
  aggregates, predicted divisions, and positions as subject results are saved.
- Creates academic years for the configured range and links fee structures to
  them. Fee structures are unique by year, term, and name.
- Adds boarder/day fee rates and bursary details. Bursaries reduce the payable
  balance, while existing gross assessment amounts are retained.
- Adds optional M-Pesa receipt numbers and converts payment dates to timestamps.

Attendance rates count Present and Late as attended and exclude Excused days
from the denominator. The monthly report is based on attendance records entered
for that month; it does not infer unrecorded school days.

The migration has not been verified against the configured live PostgreSQL
database in this environment. Back up the database before applying it, then run
the database integration tests with `RUN_DB_INTEGRATION_TESTS=1`.
