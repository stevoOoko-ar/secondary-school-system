"""Guardian and student-guardian relationship operations."""

from database.connection import get_connection

COMMUNICATION_PREFERENCES = ("SMS", "Email", "Both")


def register_guardian(first_name, last_name, phone_number, email=None):
    if not phone_number.isdigit() or len(phone_number) != 10:
        raise ValueError("Phone number must contain exactly 10 digits.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into guardians (first_name, last_name, phone_number, email)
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
                from guardians
                where first_name ilike %s or last_name ilike %s
                   or phone_number ilike %s or cast(gurdian_id as text)=%s
                order by last_name, first_name
                """,
                (pattern, pattern, pattern, search_text.strip()),
            )
            return cursor.fetchall()


def link_guardian(
    student_id, guardian_id, relationship, is_primary=False,
    communication_preference="SMS", results_notifications_opt_in=False,
):
    if not relationship.strip():
        raise ValueError("Relationship is required.")
    if communication_preference not in COMMUNICATION_PREFERENCES:
        raise ValueError("Communication preference must be SMS, Email, or Both.")
    if not isinstance(results_notifications_opt_in, bool):
        raise ValueError("Results notification opt-in must be true or false.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into student_guardians
                    (student_id, guardian_id, relationship, is_primary_contact,
                     communication_preference, results_notifications_opt_in)
                values (%s, %s, %s, %s, %s, %s)
                """,
                (
                    student_id, guardian_id, relationship.strip(), is_primary,
                    communication_preference, results_notifications_opt_in,
                ),
            )


def get_student_guardians(student_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select g.gurdian_id, g.first_name, g.last_name, g.phone_number,
                       g.email, sg.relationship, sg.is_primary_contact,
                       sg.communication_preference,
                       sg.results_notifications_opt_in
                from student_guardians sg
                join guardians g on g.gurdian_id = sg.guardian_id
                where sg.student_id = %s
                order by sg.is_primary_contact desc, g.last_name
                """,
                (student_id,),
            )
            return cursor.fetchall()


def set_results_notification_opt_in(student_id, guardian_id, opted_in):
    if not isinstance(opted_in, bool):
        raise ValueError("Results notification opt-in must be true or false.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                update student_guardians
                set results_notifications_opt_in = %s
                where student_id = %s and guardian_id = %s
                """,
                (opted_in, student_id, guardian_id),
            )
            return cursor.rowcount


# list guardians
def list_guardians():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select gurdian_id, first_name, last_name, phone_number,
                       email
                from guardians order by last_name, first_name
                """
            )
            return cursor.fetchall()
