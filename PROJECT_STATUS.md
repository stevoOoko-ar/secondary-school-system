# Project Status

## School-management goals

The application now has schema migrations, services, authenticated API routes,
and CLI/browser workflows for:

- Student contact details, guardian relationships, and year/term enrollment.
- Teacher qualifications, subject assignments, class subject offerings, and
  class teacher assignments.
- Daily or period attendance, class attendance sheets, monthly class reports,
  and individual attendance-rate reports.
- Term/session examinations, CA/test/exam result components, calculated totals,
  and configurable grade/remark ranges.

See `README.md` and `SCHEMA_COMPATIBILITY.md` for migration and reporting
semantics.

## Verification still required

- Apply `database/extensions.sql` to the configured PostgreSQL database after
  taking a backup.
- Run database-backed integration tests with `RUN_DB_INTEGRATION_TESTS=1`.
- Confirm the migration against the deployed PostgreSQL version and existing
  data before production use.
