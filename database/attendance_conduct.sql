-- Stage 6 attendance reasons, term assignment, and conduct grades.
-- Apply after schema.sql and extensions.sql. Safe to run repeatedly.

do $$
begin
    create type conduct_grade_value as enum ('A', 'B', 'C', 'D', 'E');
exception
    when duplicate_object then null;
end $$;

alter table attendance
    add column if not exists absence_reason text;
alter table attendance
    add column if not exists academic_year smallint;
alter table attendance
    add column if not exists term smallint;

do $$
begin
    if not exists (
        select 1 from pg_constraint
        where conrelid='attendance'::regclass
          and conname='attendance_academic_year_fkey'
    ) then
        alter table attendance
            add constraint attendance_academic_year_fkey
            foreign key(academic_year) references academic_years(academic_year)
            on delete restrict;
    end if;
    if not exists (
        select 1 from pg_constraint
        where conrelid='attendance'::regclass
          and conname='attendance_term_check'
    ) then
        alter table attendance
            add constraint attendance_term_check
            check(term is null or term between 1 and 3);
    end if;
    if not exists (
        select 1 from pg_constraint
        where conrelid='attendance'::regclass
          and conname='attendance_academic_period_check'
    ) then
        alter table attendance
            add constraint attendance_academic_period_check
            check((academic_year is null) = (term is null));
    end if;
end $$;

create table if not exists conduct_grades(
    conduct_grade_id integer generated always as identity primary key,
    student_id integer not null
        references students(student_id) on delete restrict,
    academic_year smallint not null
        references academic_years(academic_year) on delete restrict,
    term smallint not null check(term between 1 and 3),
    grade conduct_grade_value not null,
    remarks text,
    unique(student_id, academic_year, term)
);
