from werkzeug.security import generate_password_hash
from db import get_db_connection


def seed_demo_users():
    conn = get_db_connection()
    cur = conn.cursor()
    pw = generate_password_hash("Admin@123")

    sql = """
    INSERT INTO users (full_name, username, email, password_hash, role, is_active)
    VALUES (%s, %s, %s, %s, %s, 1)
    ON DUPLICATE KEY UPDATE
        full_name = VALUES(full_name),
        email = VALUES(email),
        password_hash = VALUES(password_hash),
        role = VALUES(role),
        is_active = 1
    """

    try:
        cur.execute(
            sql, ("System Admin", "admin", "admin@creditrisk.local", pw, "admin")
        )
        cur.execute(
            sql, ("Yohannes Officer", "yoh", "yoh@creditrisk.local", pw, "loan_officer")
        )
        conn.commit()
        print("Users ready: admin / Admin@123 and yoh / Admin@123")
    except Exception as exc:
        conn.rollback()
        print(f"Error seeding users: {exc}")
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    seed_demo_users()