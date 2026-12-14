-- Additive schema extensions. This file does not alter or recreate existing tables.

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

create table if not exists fee_structures(
    fee_structure_id integer generated always as identity primary key,
    academic_year smallint not null check(academic_year between 2026 and 2036),
    name varchar(100) not null,
    amount numeric(12, 2) not null check(amount >= 0),
    unique(academic_year, name)
);

create table if not exists student_fee_assessments(
    assessment_id integer generated always as identity primary key,
    student_id integer not null,
    fee_structure_id integer not null,
    assessment_date date not null default current_date,
    amount_due numeric(12, 2) not null check(amount_due >= 0),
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
    payment_date date not null default current_date,
    payment_method varchar(30) not null,
    reference varchar(100),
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
    created_at timestamptz not null default current_timestamp
);
