"""Guardian and student-guardian relationship operations."""

from database.connection import get_connection


def register_guardian(first_name, last_name, phone_number, email=None):
    if not phone_number.isdigit() or len(phone_number) != 10:
        raise ValueError("Phone number must contain exactly 10 digits.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into gurdians (first_name, last_name, phone_number, email)
                values (%s, %s, %s, %s)
                returning gurdian_id
                """,
                (first_name.strip(), last_name.strip(), phone_number, email),
            )
            return cursor.fetchone()[0]


def search_guardians(search_text):
    pattern = f"%{search_text.strip()}%"
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select gurdian_id, first_name, last_name, phone_number, email
                from gurdians
                where first_name ilike %s or last_name ilike %s
                   or phone_number ilike %s or cast(gurdian_id as text)=%s
                order by last_name, first_name
                """,
                (pattern, pattern, pattern, search_text.strip()),
            )
            return cursor.fetchall()


def link_guardian(student_id, gurdian_id, relationship, is_primary=False):
    if not relationship.strip():
        raise ValueError("Relationship is required.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into student_gurdians
                    (student_id, gurdian_id, relationship, is_primary_contact)
                values (%s, %s, %s, %s)
                """,
                (student_id, gurdian_id, relationship.strip(), is_primary),
            )


def get_student_guardians(student_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select g.gurdian_id, g.first_name, g.last_name, g.phone_number,
                       g.email, sg.relationship, sg.is_primary_contact
                from student_gurdians sg
                join gurdians g on g.gurdian_id = sg.gurdian_id
                where sg.student_id = %s
                order by sg.is_primary_contact desc, g.last_name
                """,
                (student_id,),
            )
            return cursor.fetchall()
