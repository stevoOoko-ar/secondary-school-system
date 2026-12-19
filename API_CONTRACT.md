# Local API Contract

The application is available only on `http://127.0.0.1:8000`.

## Authentication

- `POST /api/auth/login` accepts `{"username":"...", "password":"..."}`.
- Successful login returns a bearer token valid for eight hours of inactivity.
- `POST /api/auth/logout` requires the bearer token.
- Every protected request requires `Authorization: Bearer <token>`.

## Requests

- JSON bodies are used for `POST`, `PUT`, and `PATCH` requests.
- `GET` report and sheet endpoints accept query-string parameters.
- Dates use `YYYY-MM-DD`.
- Money values are supplied as JSON strings or numbers and are processed with
  decimal precision.

## Responses

- `200` indicates a successful update or read.
- `201` indicates a created record.
- `400` indicates invalid input.
- `401` indicates missing or expired authentication.
- `404` indicates that a record or endpoint was not found.
- `409` indicates a database uniqueness or constraint conflict.
- `500` indicates an unexpected server failure.

Errors use `{"error":"message"}`.

## Academic workflows

- `POST /api/students` accepts `admissionNumber`, `firstName`, `lastName`,
  `dateOfBirth`, and `gender`; optional identity/demographic fields are
  `nationalId`, `kemisNumber`, `boarderStatus`, `bloodGroup`, `homeCounty`, and
  `homeSubcounty`. A national ID, when supplied, must contain 7-15 digits.
  Boarding status is `Boarder`, `Day`, or `Commuter`; blood group is one of the
  standard ABO/Rh groups.
- Student search and listing can be filtered by boarding status in the CLI and
  browser student directory.
- `POST /api/guardians` accepts `firstName`, `lastName`, `phoneNumber`, and an
  optional `email`.
- `POST /api/guardian-links` accepts `studentId`, `guardianId`, `relationship`,
  `isPrimary`, and optional `communicationPreference` (`SMS`, `Email`, or
  `Both`, defaulting to `SMS`), plus `resultsNotificationsOptIn` (default
  `false`).
- `PATCH /api/guardian-links/{studentId}/{guardianId}` updates a linked
  guardian's `resultsNotificationsOptIn` consent.
- `GET /api/students/{id}/contacts` returns each linked guardian's contact
  details, relationship, primary-contact flag, preferred communication
  method, and results-notification opt-in.
- `POST /api/students/{id}/examinations/{examinationId}/send-results` sends an
  SMS summary and/or an email with the PDF report to opted-in guardians,
  respecting each guardian's saved communication preference.
- Enrollments include `studentId`, `classId`, `academicYear`, and `term`.
- `POST /api/teacher-qualifications`, `/api/class-subjects`, and
  `/api/class-teachers` manage staff qualifications and academic assignments.
- `POST /api/attendance` records one student for a class, date, and optional
  period (`periodNumber: 0` means daily attendance). `absenceReason` is
  optional; `academicYear` and `term` tag records for term reports.
- `GET /api/attendance/sheet` loads every student enrolled in a class/year/term;
  `POST /api/attendance/sheet` saves one status and optional absence reason for
  each student in that class.
- `GET /api/attendance/reports/monthly` returns per-student monthly counts and
  rates. `/api/attendance/reports/students/{id}` returns an individual rate.
- `GET /api/attendance/reports/term` returns daily attendance counts and rates
  for a class, academic year, and term. Historical rows without year/term tags
  are preserved but cannot be assigned to a term automatically.
- `POST /api/conduct-grades` records or updates a student's grade (`A`-`E`)
  and optional remarks for a term. The student must be enrolled in a class
  with a form teacher assigned for that year and term.
- `POST /api/examinations` accepts `examType` (`Mid-Term`, `Term-End`,
  `Mock-1`, `Mock-2`, or `KCSE`; defaults to `Term-End` for older clients).
- `POST /api/results` accepts `components` for CA, Test, and Exam scores, each
  with a label, score, and maximum score. The subject mark is the weighted
  percentage; grade and remark are selected from the examination's grading
  scale. KCSE saves also recalculate the best-seven 8-point aggregate,
  predicted division, and class/form positions.
- `POST /api/grading-scales`, `PUT /api/grading-scales/{id}`, and
  `DELETE /api/grading-scales/{id}` manage non-overlapping score ranges.
  Create/update payloads accept `scaleName` (defaults to `Default`).
- The bootstrap payload includes `kcseCandidates` for Form 4 students enrolled
  during each KCSE examination's year and term, including pending predictions.
- `POST /api/fee-structures` accepts `academicYear`, `term`, `name`,
  `boarderFee`, and `dayFee`. A legacy `amount` can still be supplied for a
  single-rate structure.
- `POST /api/fee-assessments` accepts `studentId`, `feeStructureId`, optional
  `amountDue` (otherwise the student's boarder/day rate is selected),
  `bursaryAmount`, `bursaryType`, and `sponsorName`. The student must have an
  enrollment matching the fee structure's academic year and term.
- `POST /api/payments` accepts an optional `mpesaReceiptNumber` alongside the
  assessment, amount, payment method, and reference.
- `POST /api/webhooks`, `/api/webhooks/incoming`, `/api/webhooks/mpesa`, and
  `/api/webhooks/daraja` accept public JSON callbacks without an application
  bearer session. Set `WEBHOOK_SECRET` to require an `X-Webhook-Secret` header
  or `Authorization: Bearer <secret>` header.
- `GET /api/fee-balances` returns balances grouped by student, academic year,
  and term; `studentId`, `academicYear`, and `term` are optional filters.
