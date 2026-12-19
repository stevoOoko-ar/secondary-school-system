-- Explicit, per-student guardian opt-in for examination result notifications.
-- Existing relationships remain opted out until consent is recorded.
alter table student_guardians
    add column if not exists results_notifications_opt_in boolean not null default false;
