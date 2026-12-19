-- Additive, rerunnable student identity and demographics migration.
alter table students
    add column if not exists national_id varchar(15);
alter table students
    add column if not exists kemis_number varchar(50);
alter table students
    add column if not exists boarder_status varchar(20) not null default 'Day';
alter table students
    add column if not exists blood_group varchar(3);
alter table students
    add column if not exists home_county varchar(100);
alter table students
    add column if not exists home_subcounty varchar(100);

create unique index if not exists idx_students_national_id_unique
    on students(national_id);
create unique index if not exists idx_students_kemis_number_unique
    on students(kemis_number);
create index if not exists idx_students_boarder_status
    on students(boarder_status);

do $$
begin
    if not exists (
        select 1 from pg_constraint
        where conrelid = 'students'::regclass
          and conname = 'students_national_id_format_check'
    ) then
        alter table students
            add constraint students_national_id_format_check
            check (national_id is null or national_id ~ '^[0-9]{7,15}$');
    end if;

    if not exists (
        select 1 from pg_constraint
        where conrelid = 'students'::regclass
          and conname = 'students_boarder_status_check'
    ) then
        alter table students
            add constraint students_boarder_status_check
            check (boarder_status in ('Boarder', 'Day', 'Commuter'));
    end if;

    if not exists (
        select 1 from pg_constraint
        where conrelid = 'students'::regclass
          and conname = 'students_blood_group_check'
    ) then
        alter table students
            add constraint students_blood_group_check
            check (blood_group is null or blood_group in ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'));
    end if;
end
$$;
