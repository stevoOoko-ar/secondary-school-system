-- Stage 7: read-only reporting views for EMIS Form A and KCSE entry exports.
-- Run after extensions.sql, student_identity.sql, and staff_compliance.sql.
-- This stage creates no tables and changes no records.

create or replace view emis_student_counts_by_year as
with latest_enrollments as (
    select distinct on (e.student_id, e.academic_year)
           e.student_id, e.class_id, e.academic_year
    from enrollments e
    order by e.student_id, e.academic_year, e.term desc, e.enrollment_id desc
),
active_enrollments as (
    select e.student_id, e.class_id, e.academic_year, s.gender, s.boarder_status
    from latest_enrollments e
    join students s on s.student_id = e.student_id
    where s.status = 'Active'
),
student_counts as (
    select academic_year,
           count(*) as total_students,
           count(*) filter (where gender = 'male') as male_students,
           count(*) filter (where gender = 'female') as female_students,
           count(*) filter (where boarder_status = 'Boarder') as boarder_students,
           count(*) filter (where boarder_status = 'Day') as day_students,
           count(*) filter (where boarder_status = 'Commuter') as commuter_students
    from active_enrollments
    group by academic_year
),
class_sizes as (
    select academic_year, class_id, count(*) as student_count
    from active_enrollments
    group by academic_year, class_id
),
average_class_sizes as (
    select academic_year, round(avg(student_count), 2) as average_class_size
    from class_sizes
    group by academic_year
)
select years.academic_year,
       (select count(*) from teachers where is_active) as staff_count,
       coalesce(students.total_students, 0) as total_students,
       coalesce(students.male_students, 0) as male_students,
       coalesce(students.female_students, 0) as female_students,
       coalesce(students.boarder_students, 0) as boarder_students,
       coalesce(students.day_students, 0) as day_students,
       coalesce(students.commuter_students, 0) as commuter_students,
       coalesce(classes.average_class_size, 0) as average_class_size
from academic_years years
left join student_counts students using (academic_year)
left join average_class_sizes classes using (academic_year);

create or replace view kcse_entry_candidates as
with latest_enrollments as (
    select distinct on (e.student_id, e.academic_year)
           e.student_id, e.class_id, e.academic_year
    from enrollments e
    order by e.student_id, e.academic_year, e.term desc, e.enrollment_id desc
)
select e.academic_year, s.admision_number, s.first_name, s.last_name,
       s.date_of_birth, s.gender, s.national_id, s.kemis_number,
       c.form_level, c.stream_name
from latest_enrollments e
join students s on s.student_id = e.student_id
join classes c on c.class_id = e.class_id
where s.status = 'Active' and c.form_level = 4;
