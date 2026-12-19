-- Additive, rerunnable extensions. Existing records are preserved during upgrades.

alter table students
    add column if not exists address text;
alter table students
    add column if not exists phone_number varchar(20);
alter table students
    add column if not exists email varchar(100);

create table if not exists attendance(
    attendance_id integer generated always as identity primary key,
    student_id integer not null,
    attendance_date date not null,
    status varchar(20) not null
        check(status in ('Present', 'Absent', 'Late', 'Excused')),
    recorded_at timestamptz not null default current_timestamp,
    unique(student_id, attendance_date),
    foreign key(student_id)
        references students(student_id)
        on delete restrict
);

alter table attendance
        add column if not exists class_id integer;
alter table attendance
        add column if not exists period_number smallint not null default 0;
alter table attendance
        drop constraint if exists attendance_student_id_attendance_date_key;

do $$
begin
        if not exists (
            select 1 from pg_constraint
            where conrelid = 'attendance'::regclass
              and conname = 'attendance_period_number_check'
        ) then
            alter table attendance
                add constraint attendance_period_number_check check(period_number >= 0);
        end if;

        if not exists (
            select 1 from pg_constraint
            where conrelid = 'attendance'::regclass
              and conname = 'attendance_class_id_fkey'
        ) then
            alter table attendance
                add constraint attendance_class_id_fkey
                foreign key(class_id) references classes(class_id) on delete restrict;
        end if;
end $$;

create unique index if not exists idx_attendance_student_class_date_period
        on attendance(student_id, coalesce(class_id, 0), attendance_date, period_number);

alter table enrollments
        add column if not exists term smallint not null default 1;

do $$
declare enrollment_constraint record;
begin
        for enrollment_constraint in
            select conname
            from pg_constraint
            where conrelid = 'enrollments'::regclass
              and contype = 'u'
              and pg_get_constraintdef(oid) = 'UNIQUE (student_id, academic_year)'
        loop
            execute format(
                'alter table enrollments drop constraint %I',
                enrollment_constraint.conname
            );
        end loop;

        if not exists (
            select 1
            from pg_constraint
            where conrelid = 'enrollments'::regclass
              and conname = 'enrollments_term_check'
        ) then
            alter table enrollments
                add constraint enrollments_term_check check(term between 1 and 3);
        end if;

        if not exists (
            select 1
            from pg_constraint
            where conrelid = 'enrollments'::regclass
              and conname = 'enrollments_student_year_term_key'
        ) then
            alter table enrollments
                add constraint enrollments_student_year_term_key
                unique(student_id, academic_year, term);
        end if;
end $$;

create table if not exists teacher_qualifications(
        qualification_id integer generated always as identity primary key,
        teacher_id integer not null,
        subject_id integer,
        qualification varchar(150) not null,
        awarding_institution varchar(150),
        obtained_date date,
        recorded_at timestamptz not null default current_timestamp,
        foreign key(teacher_id) references teachers(teacher_id) on delete restrict,
        foreign key(subject_id) references subjects(subject_id) on delete restrict
);

create table if not exists class_subjects(
        class_subject_id integer generated always as identity primary key,
        class_id integer not null,
        subject_id integer not null,
        teacher_id integer not null,
        academic_year smallint not null,
        term smallint not null check(term between 1 and 3),
        weekly_periods integer not null default 0 check(weekly_periods >= 0),
        assigned_at timestamptz not null default current_timestamp,
        unique(class_id, subject_id, teacher_id, academic_year, term),
        foreign key(class_id) references classes(class_id) on delete restrict,
        foreign key(teacher_id, subject_id)
            references teacher_subjects(teacher_id, subject_id) on delete restrict
);

create table if not exists class_teacher_assignments(
        class_id integer not null,
        teacher_id integer not null,
        academic_year smallint not null,
        term smallint not null check(term between 1 and 3),
        is_form_teacher boolean not null default true,
        assigned_at timestamptz not null default current_timestamp,
        primary key(class_id, academic_year, term),
        foreign key(class_id) references classes(class_id) on delete restrict,
        foreign key(teacher_id) references teachers(teacher_id) on delete restrict
);

create index if not exists idx_class_subjects_class_year_term
        on class_subjects(class_id, academic_year, term);
create index if not exists idx_class_teacher_assignments_teacher
        on class_teacher_assignments(teacher_id, academic_year, term);
create index if not exists idx_teacher_qualifications_teacher
        on teacher_qualifications(teacher_id, subject_id);

alter table results
        add column if not exists grade varchar(20);
alter table results
        add column if not exists remark varchar(250);

create table if not exists result_components(
        component_id integer generated always as identity primary key,
        result_id integer not null,
        component_type varchar(20) not null
            check(component_type in ('CA', 'Test', 'Exam')),
        label varchar(100) not null,
        score numeric(7, 2) not null check(score >= 0),
        maximum_score numeric(7, 2) not null check(maximum_score > 0),
        recorded_at timestamptz not null default current_timestamp,
        check(score <= maximum_score),
        unique(result_id, component_type, label),
        foreign key(result_id) references results(result_id) on delete cascade
);

create table if not exists grading_scales(
        grading_scale_id integer generated always as identity primary key,
        minimum_score numeric(5, 2) not null check(minimum_score between 0 and 100),
        maximum_score numeric(5, 2) not null check(maximum_score between 0 and 100),
        grade varchar(20) not null unique,
        remark varchar(250) not null,
        check(maximum_score >= minimum_score)
);

insert into grading_scales (minimum_score, maximum_score, grade, remark)
values
        (80, 100, 'A', 'Excellent'),
        (75, 79.99, 'A-', 'Very good'),
        (70, 74.99, 'B+', 'Good'),
        (65, 69.99, 'B', 'Above average'),
        (60, 64.99, 'B-', 'Satisfactory'),
        (55, 59.99, 'C+', 'Satisfactory'),
        (50, 54.99, 'C', 'Average'),
        (45, 49.99, 'C-', 'Below average'),
        (40, 44.99, 'D+', 'Needs improvement'),
        (35, 39.99, 'D', 'Needs improvement'),
        (30, 34.99, 'D-', 'Needs significant improvement'),
        (0, 29.99, 'E', 'Needs significant improvement')
on conflict do nothing;

update results r
set grade = g.grade, remark = g.remark
from grading_scales g
where r.grade is null
  and r.marks between g.minimum_score and g.maximum_score;

create table if not exists academic_years(
    academic_year smallint primary key check(academic_year between 2026 and 2036)
);

insert into academic_years (academic_year)
select generate_series(2026, 2036)::smallint
on conflict (academic_year) do nothing;

create table if not exists fee_structures(
    fee_structure_id integer generated always as identity primary key,
    academic_year smallint not null
        references academic_years(academic_year) on delete restrict,
    term smallint not null default 1 check(term between 1 and 3),
    name varchar(100) not null,
    amount numeric(12, 2) not null check(amount >= 0),
    boarder_fee numeric(12, 2) not null default 0 check(boarder_fee >= 0),
    day_fee numeric(12, 2) not null default 0 check(day_fee >= 0),
    unique(academic_year, term, name)
);

create table if not exists student_fee_assessments(
    assessment_id integer generated always as identity primary key,
    student_id integer not null,
    fee_structure_id integer not null,
    assessment_date date not null default current_date,
    amount_due numeric(12, 2) not null check(amount_due >= 0),
    bursary_amount numeric(12, 2) not null default 0
        check(bursary_amount >= 0 and bursary_amount <= amount_due),
    sponsor_name varchar(150),
    bursary_type varchar(20)
        check(bursary_type in ('Government', 'Private', 'Challenge', 'Talent')),
    unique(student_id, fee_structure_id),
    foreign key(student_id)
        references students(student_id)
        on delete restrict,
    foreign key(fee_structure_id)
        references fee_structures(fee_structure_id)
        on delete restrict
);

create table if not exists fee_payments(
    payment_id integer generated always as identity primary key,
    assessment_id integer not null,
    amount numeric(12, 2) not null check(amount >= 0),
    payment_date timestamptz not null default current_timestamp,
    payment_method varchar(30) not null,
    reference varchar(100),
    mpesa_receipt_number varchar(100),
    recorded_at timestamptz not null default current_timestamp,
    foreign key(assessment_id)
        references student_fee_assessments(assessment_id)
        on delete restrict
);

create table if not exists application_users(
    user_id integer generated always as identity primary key,
    username varchar(50) not null unique,
    password_hash varchar(128) not null,
    display_name varchar(100) not null,
    is_active boolean not null default TRUE,
    failed_login_attempts integer not null default 0,
    locked_until timestamptz,
    last_login_at timestamptz,
    created_at timestamptz not null default current_timestamp
);

-- Compatibility migration for databases that already have application_users.
alter table application_users
    add column if not exists failed_login_attempts integer not null default 0;
alter table application_users
    add column if not exists locked_until timestamptz;
alter table application_users
    add column if not exists last_login_at timestamptz;

create index if not exists idx_attendance_student_date
    on attendance(student_id, attendance_date);
create index if not exists idx_fee_assessments_student
    on student_fee_assessments(student_id);
create index if not exists idx_fee_assessments_structure
    on student_fee_assessments(fee_structure_id);
create index if not exists idx_fee_payments_assessment
    on fee_payments(assessment_id);
create index if not exists idx_student_guardians_guardian
    on student_guardians(guardian_id);
create index if not exists idx_results_examination
    on results(examination_id);
create index if not exists idx_results_subject
    on results(subject_id);
create index if not exists idx_result_components_result
    on result_components(result_id);
