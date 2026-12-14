-- relationship tables (one to one)
create table student_profiles(
    profile_id integer generated always as identity primary key,
    student_id integer not null unique,
    medical_notes text,
    foreign key (student_id) references students (student_id)
);

--  one to many  , students - result
create table results(
    result_id integer generated always as identity primary key,
    student_id integer not null,
    marks numeric(5,2) not null check (marks between 0 and 100),
    foreign key (student_id) references students (student_id)
);

-- many to many , students , gurdians
-- gurdians
create table gurdians(
    gurdian_id integer generated always as identity primary key,
    first_name varchar(50) not null,
    last_name varchar(50) not null,
    phone_number varchar(10) not null unique,
    email varchar(100) unique
);

-- student_guradian
create table student_gurdians(
    student_id integer not null,
    gurdian_id integer not null,
    relationship varchar(30) not null,
    is_primary_contact boolean not null default FALSE,
    primary key (student_id, gurdian_id),

    foreign key (student_id) 
        references students (student_id) on delete restrict,
    foreign key (gurdian_id) 
        references gurdians ( gurdian_id) on delete restrict

);
