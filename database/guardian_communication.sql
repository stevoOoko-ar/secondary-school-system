-- Add a communication preference for each student-guardian relationship.
alter table student_guardians
    add column if not exists communication_preference varchar(10);

update student_guardians
set communication_preference = 'SMS'
where communication_preference is null;

alter table student_guardians
    alter column communication_preference set default 'SMS';
alter table student_guardians
    alter column communication_preference set not null;

do $$
begin
    if not exists (
        select 1 from pg_constraint
        where conrelid = 'student_guardians'::regclass
          and conname = 'student_guardians_communication_preference_check'
    ) then
        alter table student_guardians
            add constraint student_guardians_communication_preference_check
            check (communication_preference in ('SMS', 'Email', 'Both'));
    end if;
end
$$;
