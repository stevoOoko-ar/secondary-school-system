-- Synthetic demonstration records for local development and testing.
-- Apply database/schema.sql and database/extensions.sql before this script.
-- Safe to re-run: inserts use stable mock identifiers and skip existing rows.

begin;

insert into classes (form_level, stream_name)
values
    (1, 'Mock Blue'),
    (2, 'Mock Green')
on conflict (form_level, stream_name) do nothing;

insert into students (
    admision_number, first_name, last_name, date_of_birth, gender, status,
    address, phone_number, email
)
values
    ('MOCK-2026-001', 'Amina', 'Otieno', date '2010-03-14', 'female', 'Active',
     'Mock address 1', '0712345101', 'amina.otieno@example.com'),
    ('MOCK-2026-002', 'Brian', 'Kamau', date '2009-08-22', 'male', 'Active',
     'Mock address 2', '0712345102', 'brian.kamau@example.com'),
    ('MOCK-2026-003', 'Cynthia', 'Wanjiku', date '2010-01-09', 'female', 'Active',
     'Mock address 3', '0712345103', 'cynthia.wanjiku@example.com'),
    ('MOCK-2026-004', 'David', 'Mwangi', date '2009-11-30', 'male', 'Active',
     'Mock address 4', '0712345104', 'david.mwangi@example.com')
on conflict (admision_number) do nothing;

insert into teachers (
    employee_number, first_name, last_name, email, phone_number, employment_date
)
values
    ('MOCK-T-001', 'Grace', 'Njeri', 'grace.njeri@example.com', '0712345201', date '2021-01-04'),
    ('MOCK-T-002', 'Peter', 'Omondi', 'peter.omondi@example.com', '0712345202', date '2020-05-11'),
    ('MOCK-T-003', 'Faith', 'Wambui', 'faith.wambui@example.com', '0712345203', date '2022-01-10'),
    ('MOCK-T-004', 'Samuel', 'Kiptoo', 'samuel.kiptoo@example.com', '0712345204', date '2019-09-02')
on conflict (employee_number) do nothing;

insert into subjects (subject_code, subject_name)
values
    ('MOCK-MAT', 'Mock Mathematics'),
    ('MOCK-ENG', 'Mock English'),
    ('MOCK-KIS', 'Mock Kiswahili'),
    ('MOCK-BIO', 'Mock Biology')
on conflict (subject_code) do nothing;

insert into guardians (first_name, last_name, phone_number, email)
values
    ('Mary', 'Otieno', '0712345301', 'mary.otieno@example.com'),
    ('James', 'Kamau', '0712345302', 'james.kamau@example.com'),
    ('Alice', 'Wanjiku', '0712345303', 'alice.wanjiku@example.com'),
    ('John', 'Mwangi', '0712345304', 'john.mwangi@example.com')
on conflict (phone_number) do nothing;

insert into student_profiles (student_id, medical_notes)
select s.student_id, 'Mock profile for demonstration.'
from students s
where s.admision_number like 'MOCK-2026-%'
on conflict (student_id) do nothing;

insert into student_guardians (
    student_id, guardian_id, relationship, is_primary_contact
)
select s.student_id, g.gurdian_id, 'Parent', true
from (values
    ('MOCK-2026-001', '0712345301'),
    ('MOCK-2026-002', '0712345302'),
    ('MOCK-2026-003', '0712345303'),
    ('MOCK-2026-004', '0712345304')
) as mock_link(admision_number, guardian_phone)
join students s on s.admision_number = mock_link.admision_number
join guardians g on g.phone_number = mock_link.guardian_phone
where true
on conflict (student_id, guardian_id) do nothing;

insert into enrollments (student_id, class_id, academic_year, term)
select s.student_id, c.class_id, 2026, 1
from (values
    ('MOCK-2026-001', 1, 'Mock Blue'),
    ('MOCK-2026-002', 1, 'Mock Blue'),
    ('MOCK-2026-003', 2, 'Mock Green'),
    ('MOCK-2026-004', 2, 'Mock Green')
) as mock_enrollment(admision_number, form_level, stream_name)
join students s on s.admision_number = mock_enrollment.admision_number
join classes c
    on c.form_level = mock_enrollment.form_level
   and c.stream_name = mock_enrollment.stream_name
where true
on conflict (student_id, academic_year, term) do nothing;

insert into teacher_subjects (teacher_id, subject_id)
select t.teacher_id, s.subject_id
from (values
    ('MOCK-T-001', 'MOCK-MAT'),
    ('MOCK-T-002', 'MOCK-ENG'),
    ('MOCK-T-003', 'MOCK-KIS'),
    ('MOCK-T-004', 'MOCK-BIO')
) as mock_assignment(employee_number, subject_code)
join teachers t on t.employee_number = mock_assignment.employee_number
join subjects s on s.subject_code = mock_assignment.subject_code
where true
on conflict (teacher_id, subject_id) do nothing;

insert into teacher_qualifications (
    teacher_id, subject_id, qualification, awarding_institution, obtained_date
)
select t.teacher_id, s.subject_id, 'Bachelor of Education', 'Mock University', date '2018-12-01'
from (values
    ('MOCK-T-001', 'MOCK-MAT'),
    ('MOCK-T-002', 'MOCK-ENG'),
    ('MOCK-T-003', 'MOCK-KIS'),
    ('MOCK-T-004', 'MOCK-BIO')
) as mock_qualification(employee_number, subject_code)
join teachers t on t.employee_number = mock_qualification.employee_number
join subjects s on s.subject_code = mock_qualification.subject_code
where not exists (
    select 1
    from teacher_qualifications q
    where q.teacher_id = t.teacher_id
      and q.subject_id = s.subject_id
      and q.qualification = 'Bachelor of Education'
      and q.awarding_institution = 'Mock University'
);

insert into class_teacher_assignments (
    class_id, teacher_id, academic_year, term
)
select c.class_id, t.teacher_id, 2026, 1
from (values
    (1, 'Mock Blue', 'MOCK-T-001'),
    (2, 'Mock Green', 'MOCK-T-003')
) as mock_class_teacher(form_level, stream_name, employee_number)
join classes c
    on c.form_level = mock_class_teacher.form_level
   and c.stream_name = mock_class_teacher.stream_name
join teachers t on t.employee_number = mock_class_teacher.employee_number
where true
on conflict (class_id, academic_year, term) do nothing;

insert into class_subjects (
    class_id, subject_id, teacher_id, academic_year, term
)
select c.class_id, s.subject_id, t.teacher_id, 2026, 1
from (values
    (1, 'Mock Blue', 'MOCK-MAT', 'MOCK-T-001'),
    (1, 'Mock Blue', 'MOCK-ENG', 'MOCK-T-002'),
    (1, 'Mock Blue', 'MOCK-KIS', 'MOCK-T-003'),
    (1, 'Mock Blue', 'MOCK-BIO', 'MOCK-T-004'),
    (2, 'Mock Green', 'MOCK-MAT', 'MOCK-T-001'),
    (2, 'Mock Green', 'MOCK-ENG', 'MOCK-T-002'),
    (2, 'Mock Green', 'MOCK-KIS', 'MOCK-T-003'),
    (2, 'Mock Green', 'MOCK-BIO', 'MOCK-T-004')
) as mock_class_subject(form_level, stream_name, subject_code, employee_number)
join classes c
    on c.form_level = mock_class_subject.form_level
   and c.stream_name = mock_class_subject.stream_name
join subjects s on s.subject_code = mock_class_subject.subject_code
join teachers t on t.employee_number = mock_class_subject.employee_number
join teacher_subjects ts
    on ts.teacher_id = t.teacher_id
   and ts.subject_id = s.subject_id
where true
on conflict (class_id, subject_id, teacher_id, academic_year, term) do nothing;

insert into attendance (student_id, class_id, attendance_date, period_number, status)
select s.student_id, c.class_id, date '2026-12-15', 0, mock_attendance.status
from (values
    ('MOCK-2026-001', 1, 'Mock Blue', 'Present'),
    ('MOCK-2026-002', 1, 'Mock Blue', 'Late'),
    ('MOCK-2026-003', 2, 'Mock Green', 'Absent'),
    ('MOCK-2026-004', 2, 'Mock Green', 'Excused')
) as mock_attendance(admision_number, form_level, stream_name, status)
join students s on s.admision_number = mock_attendance.admision_number
join classes c
    on c.form_level = mock_attendance.form_level
   and c.stream_name = mock_attendance.stream_name
where true
on conflict do nothing;

insert into examinations (exam_name, academic_year, term, start_date, end_date)
values ('Mock Term 1 Examination', 2026, 1, date '2026-03-02', date '2026-03-13')
on conflict (academic_year, term, exam_name) do nothing;

insert into results (student_id, subject_id, examination_id, marks, grade, remark)
select s.student_id, sub.subject_id, e.examination_id, mock_result.marks,
       gs.grade, gs.remark
from (values
    ('MOCK-2026-001', 'MOCK-ENG', 86.00),
    ('MOCK-2026-001', 'MOCK-MAT', 80.00),
    ('MOCK-2026-002', 'MOCK-ENG', 74.00),
    ('MOCK-2026-002', 'MOCK-MAT', 68.00),
    ('MOCK-2026-003', 'MOCK-ENG', 59.00),
    ('MOCK-2026-003', 'MOCK-MAT', 43.00),
    ('MOCK-2026-004', 'MOCK-ENG', 91.00),
    ('MOCK-2026-004', 'MOCK-MAT', 77.00)
) as mock_result(admision_number, subject_code, marks)
join students s on s.admision_number = mock_result.admision_number
join subjects sub on sub.subject_code = mock_result.subject_code
join examinations e
    on e.academic_year = 2026
   and e.term = 1
   and e.exam_name = 'Mock Term 1 Examination'
join grading_scales gs
    on mock_result.marks between gs.minimum_score and gs.maximum_score
where true
on conflict (student_id, subject_id, examination_id) do nothing;

insert into result_components (
    result_id, component_type, label, score, maximum_score
)
select r.result_id, mock_component.component_type, mock_component.label,
       mock_component.score, mock_component.maximum_score
from (values
    ('MOCK-2026-001', 'MOCK-ENG', 'CA', 'Continuous assessment', 18.00, 20.00),
    ('MOCK-2026-001', 'MOCK-ENG', 'Test', 'Term test', 16.00, 20.00),
    ('MOCK-2026-001', 'MOCK-ENG', 'Exam', 'Final examination', 52.00, 60.00),
    ('MOCK-2026-001', 'MOCK-MAT', 'CA', 'Continuous assessment', 17.00, 20.00),
    ('MOCK-2026-001', 'MOCK-MAT', 'Test', 'Term test', 15.00, 20.00),
    ('MOCK-2026-001', 'MOCK-MAT', 'Exam', 'Final examination', 48.00, 60.00),
    ('MOCK-2026-002', 'MOCK-ENG', 'CA', 'Continuous assessment', 15.00, 20.00),
    ('MOCK-2026-002', 'MOCK-ENG', 'Test', 'Term test', 14.00, 20.00),
    ('MOCK-2026-002', 'MOCK-ENG', 'Exam', 'Final examination', 45.00, 60.00),
    ('MOCK-2026-002', 'MOCK-MAT', 'CA', 'Continuous assessment', 14.00, 20.00),
    ('MOCK-2026-002', 'MOCK-MAT', 'Test', 'Term test', 13.00, 20.00),
    ('MOCK-2026-002', 'MOCK-MAT', 'Exam', 'Final examination', 41.00, 60.00),
    ('MOCK-2026-003', 'MOCK-ENG', 'CA', 'Continuous assessment', 12.00, 20.00),
    ('MOCK-2026-003', 'MOCK-ENG', 'Test', 'Term test', 11.00, 20.00),
    ('MOCK-2026-003', 'MOCK-ENG', 'Exam', 'Final examination', 36.00, 60.00),
    ('MOCK-2026-003', 'MOCK-MAT', 'CA', 'Continuous assessment', 9.00, 20.00),
    ('MOCK-2026-003', 'MOCK-MAT', 'Test', 'Term test', 8.00, 20.00),
    ('MOCK-2026-003', 'MOCK-MAT', 'Exam', 'Final examination', 26.00, 60.00),
    ('MOCK-2026-004', 'MOCK-ENG', 'CA', 'Continuous assessment', 19.00, 20.00),
    ('MOCK-2026-004', 'MOCK-ENG', 'Test', 'Term test', 18.00, 20.00),
    ('MOCK-2026-004', 'MOCK-ENG', 'Exam', 'Final examination', 54.00, 60.00),
    ('MOCK-2026-004', 'MOCK-MAT', 'CA', 'Continuous assessment', 16.00, 20.00),
    ('MOCK-2026-004', 'MOCK-MAT', 'Test', 'Term test', 15.00, 20.00),
    ('MOCK-2026-004', 'MOCK-MAT', 'Exam', 'Final examination', 46.00, 60.00)
) as mock_component(
    admision_number, subject_code, component_type, label, score, maximum_score
)
join students s on s.admision_number = mock_component.admision_number
join subjects sub on sub.subject_code = mock_component.subject_code
join examinations e
    on e.academic_year = 2026
   and e.term = 1
   and e.exam_name = 'Mock Term 1 Examination'
join results r
    on r.student_id = s.student_id
   and r.subject_id = sub.subject_id
   and r.examination_id = e.examination_id
where true
on conflict (result_id, component_type, label) do nothing;

insert into fee_structures (
    academic_year, term, name, amount, boarder_fee, day_fee
)
values (2026, 1, 'Mock Term 1 Tuition', 12000.00, 12000.00, 12000.00)
on conflict (academic_year, term, name) do nothing;

insert into student_fee_assessments (student_id, fee_structure_id, amount_due)
select s.student_id, fs.fee_structure_id, 12000.00
from students s
join fee_structures fs
    on fs.academic_year = 2026
   and fs.term = 1
   and fs.name = 'Mock Term 1 Tuition'
where s.admision_number like 'MOCK-2026-%'
on conflict (student_id, fee_structure_id) do nothing;

insert into fee_payments (assessment_id, amount, payment_date, payment_method, reference)
select a.assessment_id, mock_payment.amount, date '2026-03-10',
       'Mobile Money', mock_payment.reference
from (values
    ('MOCK-2026-001', 6000.00, 'MOCK-PAY-001'),
    ('MOCK-2026-002', 12000.00, 'MOCK-PAY-002'),
    ('MOCK-2026-003', 5000.00, 'MOCK-PAY-003'),
    ('MOCK-2026-004', 12000.00, 'MOCK-PAY-004')
) as mock_payment(admision_number, amount, reference)
join students s on s.admision_number = mock_payment.admision_number
join fee_structures fs
    on fs.academic_year = 2026
   and fs.term = 1
   and fs.name = 'Mock Term 1 Tuition'
join student_fee_assessments a
    on a.student_id = s.student_id
   and a.fee_structure_id = fs.fee_structure_id
where not exists (
    select 1
    from fee_payments existing
    where existing.reference = mock_payment.reference
);

commit;
