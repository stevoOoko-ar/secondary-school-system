"""Database reads used to hydrate the authenticated browser application."""

from datetime import date

from database.connection import get_connection
from services.enrollment_service import transfer_student


def get_management_data(names=None):
    queries = {
        "students": (
            """
            select s.student_id, s.admision_number, s.first_name, s.last_name,
                   s.date_of_birth, s.gender, s.status, s.address,
                   s.phone_number, s.email, p.medical_notes, s.national_id,
                   s.kemis_number, s.boarder_status, s.blood_group,
                   s.home_county, s.home_subcounty
            from students s
            left join student_profiles p on p.student_id=s.student_id
            order by s.last_name, s.first_name
            """,
            (
                "id", "admissionNumber", "firstName", "lastName",
                "dateOfBirth", "gender", "status", "address", "phoneNumber",
                "email", "medicalNotes", "nationalId", "kemisNumber",
                "boarderStatus", "bloodGroup", "homeCounty", "homeSubcounty",
            ),
        ),
        "guardians": (
            """
            select gurdian_id, first_name, last_name, phone_number, email
            from guardians order by last_name, first_name
            """,
            ("id", "firstName", "lastName", "phoneNumber", "email"),
        ),
        "guardianLinks": (
            """
            select student_id, guardian_id, relationship, is_primary_contact,
                   communication_preference, results_notifications_opt_in
            from student_guardians order by student_id, is_primary_contact desc
            """,
            (
                "studentId", "guardianId", "relationship", "isPrimary",
                "communicationPreference", "resultsNotificationsOptIn",
            ),
        ),
        "teachers": (
            """
            select teacher_id, employee_number, ts_number, qualification,
                   first_name, last_name, email, phone_number, employment_date,
                   is_active
            from teachers order by last_name, first_name
            """,
            (
                "id", "employeeNumber", "tsNumber", "qualification",
                "firstName", "lastName", "email", "phoneNumber",
                "employmentDate", "isActive",
            ),
        ),
        "teacherQualifications": (
            """
            select qualification_id, teacher_id, subject_id, qualification,
                   awarding_institution, obtained_date
            from teacher_qualifications
            order by teacher_id, qualification
            """,
            (
                "id", "teacherId", "subjectId", "qualification",
                "awardingInstitution", "obtainedDate",
            ),
        ),
        "classes": (
            """
            select class_id, form_level, stream_name
            from classes order by form_level, stream_name
            """,
            ("id", "formLevel", "streamName"),
        ),
        "enrollments": (
            """
            select enrollment_id, student_id, class_id, academic_year, term, enrollment_date
            from enrollments order by academic_year desc, term desc, enrollment_id
            """,
            ("id", "studentId", "classId", "academicYear", "term", "enrollmentDate"),
        ),
        "subjects": (
            """
            select subject_id, subject_code, subject_name
            from subjects order by subject_name
            """,
            ("id", "subjectCode", "subjectName"),
        ),
        "teacherSubjects": (
            """
            select teacher_id, subject_id from teacher_subjects
            order by teacher_id, subject_id
            """,
            ("teacherId", "subjectId"),
        ),
        "classSubjects": (
            """
            select cs.class_subject_id, cs.class_id, cs.subject_id, cs.teacher_id,
                   cs.academic_year, cs.term, cs.weekly_periods,
                   c.form_level, c.stream_name,
                   s.subject_code, s.subject_name, t.first_name, t.last_name
            from class_subjects cs
            join classes c on c.class_id=cs.class_id
            join subjects s on s.subject_id=cs.subject_id
            join teachers t on t.teacher_id=cs.teacher_id
            order by cs.academic_year desc, cs.term, c.form_level,
                     c.stream_name, s.subject_name, t.last_name
            """,
            (
                "id", "classId", "subjectId", "teacherId", "academicYear",
                "term", "weeklyPeriods", "formLevel", "streamName",
                "subjectCode", "subjectName",
                "teacherFirstName", "teacherLastName",
            ),
        ),
        "classTeachers": (
            """
            select a.class_id, a.teacher_id, a.academic_year, a.term,
                   a.is_form_teacher,
                   c.form_level, c.stream_name, t.first_name, t.last_name
            from class_teacher_assignments a
            join classes c on c.class_id=a.class_id
            join teachers t on t.teacher_id=a.teacher_id
            order by a.academic_year desc, a.term, c.form_level, c.stream_name
            """,
            (
                "classId", "teacherId", "academicYear", "term", "isFormTeacher",
                "formLevel",
                "streamName", "teacherFirstName", "teacherLastName",
            ),
        ),
        "attendance": (
            """
            select attendance_id, student_id, class_id, attendance_date,
                   period_number, status, absence_reason, academic_year, term
            from attendance order by attendance_date desc, attendance_id
            """,
            (
                "id", "studentId", "classId", "attendanceDate", "periodNumber",
                "status", "absenceReason", "academicYear", "term",
            ),
        ),
        "conductGrades": (
            """
            select conduct_grade_id, student_id, academic_year, term, grade,
                   remarks
            from conduct_grades
            order by academic_year desc, term, student_id
            """,
            (
                "id", "studentId", "academicYear", "term", "grade", "remarks",
            ),
        ),
        "examinations": (
            """
            select examination_id, exam_name, academic_year, term, start_date,
                   end_date, exam_type::text
            from examinations order by academic_year desc, term, exam_name
            """,
            (
                "id", "examName", "academicYear", "term", "startDate", "endDate",
                "examType",
            ),
        ),
        "results": (
            """
            select result_id, student_id, subject_id, examination_id, marks, grade,
                   remark, aggregate, division::text, class_position, form_position
            from results order by examination_id desc, subject_id, student_id
            """,
            (
                "id", "studentId", "subjectId", "examinationId", "marks", "grade",
                "remark", "aggregate", "division", "classPosition", "formPosition",
            ),
        ),
        "resultComponents": (
            """
            select component_id, result_id, component_type, label, score, maximum_score
            from result_components order by result_id, component_type, label
            """,
            ("id", "resultId", "componentType", "label", "score", "maximumScore"),
        ),
        "gradingScales": (
            """
            select grading_scale_id, minimum_score, maximum_score, grade, remark,
                   scale_name
            from grading_scales order by scale_name, minimum_score desc
            """,
            ("id", "minimumScore", "maximumScore", "grade", "remark", "scaleName"),
        ),
        "kcseCandidates": (
            """
            select e.examination_id, e.exam_name, e.academic_year,
                   s.student_id, s.admision_number, s.first_name, s.last_name,
                   max(r.aggregate), max(r.division::text), max(r.class_position),
                   max(r.form_position), count(r.result_id)
            from examinations e
            join lateral (
                select distinct on (student_id) student_id, class_id
                from enrollments
                where academic_year=e.academic_year and term<=e.term
                order by student_id, term desc
            ) en on true
            join classes c on c.class_id=en.class_id and c.form_level=4
            join students s on s.student_id=en.student_id
            left join results r
              on r.examination_id=e.examination_id and r.student_id=s.student_id
            where e.exam_type='KCSE'
            group by e.examination_id, e.exam_name, e.academic_year,
                     s.student_id, s.admision_number, s.first_name, s.last_name
            order by e.academic_year desc, s.last_name, s.first_name
            """,
            (
                "examinationId", "examName", "academicYear", "studentId",
                "admissionNumber", "firstName", "lastName", "aggregate",
                "predictedDivision", "classPosition", "formPosition",
                "resultCount",
            ),
        ),
        "feeStructures": (
            """
            select fee_structure_id, academic_year, term, name, amount,
                   boarder_fee, day_fee
            from fee_structures order by academic_year desc, term, name
            """,
            (
                "id", "academicYear", "term", "name", "amount",
                "boarderFee", "dayFee",
            ),
        ),
        "feeAssessments": (
            """
            select assessment_id, student_id, fee_structure_id, amount_due,
                   bursary_amount, sponsor_name, bursary_type, assessment_date
            from student_fee_assessments order by assessment_id
            """,
            (
                "id", "studentId", "feeStructureId", "amountDue",
                "bursaryAmount", "sponsorName", "bursaryType", "assessmentDate",
            ),
        ),
        "payments": (
            """
            select payment_id, assessment_id, amount, payment_method, reference,
                   mpesa_receipt_number, payment_date
            from fee_payments order by payment_date desc, payment_id desc
            """,
            (
                "id", "assessmentId", "amount", "paymentMethod", "reference",
                "mpesaReceiptNumber", "paymentDate",
            ),
        ),
    }

    with get_connection() as connection:
        with connection.cursor() as cursor:
            data = {}
            for name, (query, fields) in queries.items():
                if names is not None and name not in names:
                    continue
                cursor.execute(query)
                data[name] = [
                    dict(zip(fields, row))
                    for row in cursor.fetchall()
                ]
    data["currentAcademicYear"] = date.today().year
    return data


def transfer_enrollment(enrollment_id, class_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "select student_id, academic_year, term from enrollments where enrollment_id=%s",
                (enrollment_id,),
            )
            enrollment = cursor.fetchone()
    if enrollment is None:
        return 0

    return transfer_student(enrollment[0], class_id, enrollment[1], enrollment[2])
