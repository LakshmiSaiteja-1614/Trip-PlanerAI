
import sqlite3
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

DATABASE_NAME = "tripplanner.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    return connection


# Register a new user
def register_user(username, email, password):

    connection = get_connection()

    try:
        hashed_password = generate_password_hash(password)

        connection.execute("""
            INSERT INTO users (username, email, password)
            VALUES (?, ?, ?)
        """, (
            username,
            email,
            hashed_password
        ))

        connection.commit()

        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        connection.close()


# Find user by email
def get_user_by_email(email):

    connection = get_connection()

    user = connection.execute("""
        SELECT *
        FROM users
        WHERE email = ?
    """, (email,)).fetchone()

    connection.close()

    return user


# Find user by ID
def get_user_by_id(user_id):

    connection = get_connection()

    user = connection.execute("""
        SELECT *
        FROM users
        WHERE id = ?
    """, (user_id,)).fetchone()

    connection.close()

    return user


# Verify login password
def verify_password(user, password):

    if user and check_password_hash(
        user["password"],
        password
    ):
        return True

    return False


# Change existing password
def change_user_password(
    user_id,
    current_password,
    new_password
):

    connection = get_connection()

    user = connection.execute("""
        SELECT *
        FROM users
        WHERE id = ?
    """, (user_id,)).fetchone()

    if not user or not check_password_hash(
        user["password"],
        current_password
    ):
        connection.close()
        return False

    hashed_password = generate_password_hash(
        new_password
    )

    connection.execute("""
        UPDATE users
        SET password = ?
        WHERE id = ?
    """, (
        hashed_password,
        user_id
    ))

    connection.commit()
    connection.close()

    return True
 