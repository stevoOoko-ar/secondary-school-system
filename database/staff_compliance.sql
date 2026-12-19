-- Stage 3: staff compliance and workload fields.
-- Run after schema.sql and extensions.sql. Safe to re-run.

alter table teachers
    add column if not exists ts_number varchar(30);
alter table teachers
    add column if not exists qualification varchar(150);

do $$
begin
    if not exists (
        select 1 from pg_constraint
        where conrelid = 'teachers'::regclass
          and conname = 'teachers_ts_number_key'
    ) then
        alter table teachers
            add constraint teachers_ts_number_key unique(ts_number);
    end if;
end
$$;

alter table class_subjects
    add column if not exists weekly_periods integer not null default 0;
alter table class_teacher_assignments
    add column if not exists is_form_teacher boolean not null default true;

do $$
begin
    if not exists (
        select 1 from pg_constraint
        where conrelid = 'class_subjects'::regclass
          and conname = 'class_subjects_weekly_periods_check'
    ) then
        alter table class_subjects
            add constraint class_subjects_weekly_periods_check
            check(weekly_periods >= 0);
    end if;
end
$$;
