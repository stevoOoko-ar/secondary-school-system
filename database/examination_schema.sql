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