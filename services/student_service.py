"""Student registration and record management."""

from datetime import date
import re


from database.connection import get_connection

VALID_STATUSES = ("Active", "Transfered", "Graduated", "Withdrawn")
BOARDER_STATUSES = ("Boarder", "Day", "Commuter")
BLOOD_GROUPS = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")


def _optional_value(value):
    return value.strip() if value and value.strip() else None


def _validate_identity(national_id, kemis_number, boarder_status, blood_group):
    national_id = _optional_value(national_id)
    kemis_number = _optional_value(kemis_number)
    boarder_status = _optional_value(boarder_status)
    blood_group = _optional_value(blood_group)
    if national_id and not re.fullmatch(r"[0-9]{7,15}", national_id):
        raise ValueError("National ID must contain 7 to 15 digits.")
    if boarder_status is not None and boarder_status not in BOARDER_STATUSES:
        raise ValueError("Boarder status must be Boarder, Day, or Commuter.")
    if blood_group and blood_group not in BLOOD_GROUPS:
        raise ValueError("Blood group must be a valid ABO/Rh group.")
    return national_id, kemis_number, boarder_status, blood_group


def validate_admission_number(admission_number):
    admission_number = admission_number.strip()
    if not re.fullmatch(r"[A-Za-z0-9-]+", admission_number):
        raise ValueError("Admission number may contain letters, numbers, and hyphens.")
    return admission_number


def _validate_contact(phone_number, email):
    if phone_number and not re.fullmatch(r"\+?[0-9][0-9 -]{5,19}", phone_number.strip()):
        raise ValueError("Student phone number is invalid.")
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
        raise ValueError("Student email address is invalid.")


def register_student(
    admission_number, first_name, last_name, date_of_birth, gender,
    address=None, phone_number=None, email=None, national_id=None,
    kemis_number=None, boarder_status="Day", blood_group=None,
    home_county=None, home_subcounty=None,
):

    # used for testing
    # convert the date_of_birth string to date object
    #date_object = datetime.strptime(date_of_birth, "%Y-%m-%d").date()

    if gender not in ("male", "female"):
        raise ValueError("Gender must be male or female.")
    if date_of_birth >= date.today():
        raise ValueError("Date of birth must be in the past.")
    if not first_name.strip() or not last_name.strip():
        raise ValueError("First and last names are required.")
    _validate_contact(phone_number, email)
    national_id, kemis_number, boarder_status, blood_group = _validate_identity(
        national_id, kemis_number, boarder_status, blood_group
    )
    boarder_status = boarder_status or "Day"

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into students
                    (admision_number, first_name, last_name, date_of_birth, gender,
                     address, phone_number, email, national_id, kemis_number,
                     boarder_status, blood_group, home_county, home_subcounty)
                values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                returning student_id
                """,
                (
                    validate_admission_number(admission_number),
                    first_name.strip(),
                    last_name.strip(),
                    date_of_birth,
                    gender,
                    address.strip() if address else None,
                    phone_number.strip() if phone_number else None,
                    email.strip() if email else None,
                    national_id,
                    kemis_number,
                    boarder_status,
                    blood_group,
                    _optional_value(home_county),
                    _optional_value(home_subcounty),
                ),
            )
            return cursor.fetchone()[0]

#print(register_student('ed202-34567', 'john', 'omondi', '2004-09-06', 'male'))

def get_student(student_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select student_id, admision_number, first_name, last_name,
                       date_of_birth, gender, admision_date, status,
                       address, phone_number, email, national_id, kemis_number,
                       boarder_status, blood_group, home_county, home_subcounty
                from students where student_id = %s
                """,
                (student_id,),
            )
            return cursor.fetchone()

#print(get_student(2))
#print(get_student(1))

def list_students():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select student_id, admision_number, first_name, last_name,
                       date_of_birth, gender, status, address, phone_number, email,
                       national_id, kemis_number, boarder_status, blood_group,
                       home_county, home_subcounty
                from students order by last_name, first_name
                """
            )
            return cursor.fetchall()

#print(list_students())
def search_students(search_text, boarder_status=None):
    if boarder_status is not None and boarder_status not in BOARDER_STATUSES:
        raise ValueError("Invalid boarder status.")
    pattern = f"%{search_text.strip()}%"
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select student_id, admision_number, first_name, last_name,
                       date_of_birth, gender, status, address, phone_number, email,
                       national_id, kemis_number, boarder_status, blood_group,
                       home_county, home_subcounty
                from students
                where (admision_number ilike %s
                   or first_name ilike %s
                   or last_name ilike %s
                   or status ilike %s)
                   and (%s is null or boarder_status = %s)
                order by last_name, first_name
                """,
                (pattern, pattern, pattern, pattern, boarder_status, boarder_status),
            )
            return cursor.fetchall()
#print(search_students('steven'))

def update_student(
    student_id, first_name, last_name, date_of_birth, gender,
    address=None, phone_number=None, email=None, national_id=None,
    kemis_number=None, boarder_status=None, blood_group=None,
    home_county=None, home_subcounty=None,
):
    if gender not in ("male", "female"):
        raise ValueError("Gender must be male or female.")
    if date_of_birth >= date.today():
        raise ValueError("Date of birth must be in the past.")
    if not first_name.strip() or not last_name.strip():
        raise ValueError("First and last names are required.")
    _validate_contact(phone_number, email)
    national_id, kemis_number, boarder_status, blood_group = _validate_identity(
        national_id, kemis_number, boarder_status, blood_group
    )
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                update students
                set first_name=%s, last_name=%s, date_of_birth=%s, gender=%s,
                    address=%s, phone_number=%s, email=%s, national_id=%s,
                    kemis_number=%s, boarder_status=coalesce(%s, boarder_status),
                    blood_group=%s,
                    home_county=%s, home_subcounty=%s
                where student_id=%s
                """,
                (
                    first_name.strip(), last_name.strip(), date_of_birth, gender,
                    address.strip() if address else None,
                    phone_number.strip() if phone_number else None,
                    email.strip() if email else None,
                    national_id,
                    kemis_number,
                    boarder_status,
                    blood_group,
                    _optional_value(home_county),
                    _optional_value(home_subcounty),
                    student_id,
                ),
            )
            return cursor.rowcount


def set_student_status(student_id, status):
    if status not in VALID_STATUSES:
        raise ValueError("Invalid student status.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "update students set status=%s where student_id=%s",
                (status, student_id),
            )
            return cursor.rowcount


def get_student_profile(student_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select profile_id, student_id, medical_notes
                from student_profiles
                where student_id=%s
                """,
                (student_id,),
            )
            return cursor.fetchone()


def upsert_student_profile(student_id, medical_notes):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into student_profiles (student_id, medical_notes)
                values (%s, %s)
                on conflict (student_id)
                do update set medical_notes=excluded.medical_notes
                returning profile_id
                """,
                (student_id, medical_notes),
            )
            return cursor.fetchone()[0]