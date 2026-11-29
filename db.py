from pathlib import Path
import re
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash
from config import Config

BASE_DIR = Path(__file__).resolve().parent


def _ssl_kwargs() -> dict:
    kwargs = {"ssl_disabled": False}
    if Config.MYSQL_SSL_CA:
        kwargs["ssl_ca"] = Config.MYSQL_SSL_CA
        kwargs["ssl_verify_cert"] = True
    return kwargs


def get_server_connection():
    return mysql.connector.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        **_ssl_kwargs(),
    )


def get_db_connection():
    return mysql.connector.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DATABASE,
        **_ssl_kwargs(),
    )


def _strip_sql_comments(sql_text: str) -> str:
    without_block = re.sub(r"/\*.*?\*/", "", sql_text, flags=re.DOTALL)
    lines = [
        line for line in without_block.splitlines()
        if not line.strip().startswith("--")
    ]
    return "\n".join(lines)


def init_database():
    schema_path = BASE_DIR / "database" / "schema.sql"
    raw_sql = schema_path.read_text(encoding="utf-8")
    clean_sql = _strip_sql_comments(raw_sql)

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        for statement in clean_sql.split(";"):
            stmt = statement.strip()
            if stmt:
                if re.match(r"^(CREATE\s+DATABASE|USE)\b", stmt, flags=re.IGNORECASE):
                    continue
                cursor.execute(stmt)
        conn.commit()
    except Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

    seed_default_users()


def seed_default_users():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        default_users = [
            ("System Admin", "admin", "admin@creditrisk.local", "Admin@123", "admin"),
            ("Senior Loan Officer", "officer1", "officer1@creditrisk.local", "Officer@123", "loan_officer"),
        ]
        for full_name, username, email, raw_pw, role in default_users:
            cursor.execute(
                "SELECT id FROM users WHERE username = %s OR email = %s",
                (username, email),
            )
            if not cursor.fetchone():
                pw_hash = generate_password_hash(raw_pw)
                cursor.execute(
                    """
                    INSERT INTO users (full_name, username, email, password_hash, role)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (full_name, username, email, pw_hash, role),
                )
        conn.commit()
    except Error as err:
        conn.rollback()
        print(f"Seed error: {err}")
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    init_database()
    print(f"Database '{Config.MYSQL_DATABASE}' initialized and default users seeded.")
