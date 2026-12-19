
create table classes(
    class_id integer generated always as identity primary key,
    form_level smallint not null check(form_level between 1 and 4),
    stream_name varchar(30) not null,
    unique(form_level, stream_name)
);

create table students(
    student_id integer generated always as identity primary key,
    admision_number varchar(20) not null unique,
    first_name varchar(50) not null,
    last_name varchar(50) not null,
    date_of_birth date not null,
    gender varchar(10) not null check(gender in('male', 'female')),
    admision_date date not null default current_date,
    status varchar(20) not null default 'Active' check(status in ('Active', 'Transfered', 'Graduated', 'Withdrawn'))
);
create table teachers(
    teacher_id integer generated always as identity primary key,
    employee_number varchar(20) not null unique,
    ts_number varchar(30) unique,
    qualification varchar(150),
    first_name varchar(50) not null,
    last_name varchar(50) not null,
    email varchar(100) unique,
    phone_number varchar(10),
    employment_date date not null,
    is_active boolean not null default TRUE
);

create table subjects(
    subject_id integer generated always as identity primary key,
    subject_code varchar(10) not null unique,
    subject_name varchar(60) not null unique
);

-- tearcher - subject relationship
create table teacher_subjects(
    teacher_id integer not null,
    subject_id integer not null,
    assigned_at timestamptz not null default current_timestamp,

    primary key(teacher_id, subject_id),
    foreign key(teacher_id) 
        references teachers(teacher_id) 
        on delete restrict,

    foreign key(subject_id) 
        references subjects(subject_id) 
        on delete restrict
);

create table enrollments(
    enrollment_id integer generated always as identity primary key,
    student_id integer not null,
    class_id integer not null,
    academic_year smallint not null check(academic_year between 2026 and 2036),
    enrollment_date date not null default current_date,

    unique(student_id, academic_year),

    foreign key(student_id) 
        references students(student_id) 
        on delete restrict,

    foreign key(class_id) 
        references classes(class_id) 
        on delete restrict
);

create table examinations(
    examination_id integer generated always as identity primary key,

    exam_name varchar(100) not null,
    academic_year smallint not null,

    term smallint not null check(term between 1 and 3),

    start_date date not null,
    end_date date not null,

    check(end_date >= start_date),

    unique(academic_year, term, exam_name)
);

-- this table references : students, examination, subjects
create table results (
    result_id integer generated always as identity primary key,
    student_id integer not null,
    subject_id integer not null,
    examination_id integer not null,
    marks numeric(5, 2) not null check(marks between 0 and 100),
    recorded_at timestamptz not null default current_timestamp,
    unique(student_id, subject_id, examination_id),
    foreign key (student_id) 
        references students (student_id) on delete restrict,
    foreign key (subject_id) 
        references subjects (subject_id) on delete restrict,
    foreign key (examination_id) 
        references examinations (examination_id) on delete restrict
);

-- relationship tables (one to one)
create table student_profiles(
    profile_id integer generated always as identity primary key,
    student_id integer not null unique,
    medical_notes text,
    foreign key (student_id) references students (student_id)
);



-- many to many, students, guardians
create table guardians(
    gurdian_id integer generated always as identity primary key,
    first_name varchar(50) not null,
    last_name varchar(50) not null,
    phone_number varchar(10) not null unique,
    email varchar(100) unique
);

create table student_guardians(
    student_id integer not null,
    guardian_id integer not null,
    relationship varchar(30) not null,
    is_primary_contact boolean not null default FALSE,
    communication_preference varchar(10) not null default 'SMS',
    primary key (student_id, guardian_id),
    constraint student_guardians_communication_preference_check
        check (communication_preference in ('SMS', 'Email', 'Both')),

    foreign key (student_id) 
        references students (student_id) on delete restrict,
    foreign key (guardian_id) 
        references guardians (gurdian_id) on delete restrict

);


