-- Stage 5 examination types, named grading scales, and KCSE result summaries.
-- Apply after schema.sql and extensions.sql. Safe to run repeatedly.

do $$
begin
    create type examination_type as enum (
        'Mid-Term', 'Term-End', 'Mock-1', 'Mock-2', 'KCSE'
    );
exception
    when duplicate_object then null;
end $$;

do $$
begin
    create type kcse_division as enum ('I', 'II', 'III', 'IV', 'E', 'NULL');
exception
    when duplicate_object then null;
end $$;

alter table examinations
    add column if not exists exam_type examination_type not null default 'Term-End';

alter table grading_scales
    add column if not exists scale_name varchar(80) not null default 'Default';

alter table grading_scales
    drop constraint if exists grading_scales_grade_key;

create unique index if not exists idx_grading_scales_name_grade
    on grading_scales(scale_name, grade);

alter table results
    add column if not exists aggregate numeric(7, 2);
alter table results
    add column if not exists division kcse_division not null default 'NULL';
alter table results
    add column if not exists class_position integer;
alter table results
    add column if not exists form_position integer;

insert into grading_scales
    (scale_name, minimum_score, maximum_score, grade, remark)
values
    ('KCSE 8-Point', 80, 100, 'A', 'Excellent'),
    ('KCSE 8-Point', 75, 79.99, 'A-', 'Very good'),
    ('KCSE 8-Point', 70, 74.99, 'B+', 'Good'),
    ('KCSE 8-Point', 65, 69.99, 'B', 'Above average'),
    ('KCSE 8-Point', 60, 64.99, 'B-', 'Satisfactory'),
    ('KCSE 8-Point', 55, 59.99, 'C+', 'Satisfactory'),
    ('KCSE 8-Point', 50, 54.99, 'C', 'Average'),
    ('KCSE 8-Point', 45, 49.99, 'D', 'Needs improvement'),
    ('KCSE 8-Point', 0, 44.99, 'F', 'Needs significant improvement')
on conflict (scale_name, grade) do nothing;
