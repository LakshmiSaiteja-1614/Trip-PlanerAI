
import sqlite3
import json

DATABASE_NAME = "tripplanner.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    return connection


# Create users table
def create_user_table():
    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()


# Create trips table
def create_trip_table():
    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS trips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            destination TEXT NOT NULL,
            budget REAL NOT NULL,
            duration INTEGER NOT NULL,
            interests TEXT NOT NULL,
            travel_style TEXT NOT NULL,
            itinerary TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    connection.commit()
    connection.close()


# Save a generated trip
def save_trip(
    user_id,
    destination,
    budget,
    duration,
    interests,
    travel_style,
    itinerary
):
    connection = get_connection()

    connection.execute("""
        INSERT INTO trips (
            user_id,
            destination,
            budget,
            duration,
            interests,
            travel_style,
            itinerary
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        destination,
        budget,
        duration,
        json.dumps(interests),
        travel_style,
        json.dumps(itinerary)
    ))

    connection.commit()
    connection.close()


# Get trips belonging to a user
def get_user_trips(user_id):
    connection = get_connection()

    trips = connection.execute("""
        SELECT *
        FROM trips
        WHERE user_id = ?
        ORDER BY id DESC
    """, (user_id,)).fetchall()

    connection.close()

    return trips


# Get one particular trip
def get_trip_by_id(trip_id, user_id):
    connection = get_connection()

    trip = connection.execute("""
        SELECT *
        FROM trips
        WHERE id = ? AND user_id = ?
    """, (trip_id, user_id)).fetchone()

    connection.close()

    return trip


# Delete a saved trip
def delete_trip(trip_id, user_id):
    connection = get_connection()

    cursor = connection.execute("""
        DELETE FROM trips
        WHERE id = ? AND user_id = ?
    """, (trip_id, user_id))

    connection.commit()

    deleted = cursor.rowcount > 0

    connection.close()

    return deleted


# Dashboard statistics
def get_dashboard_stats(user_id):
    connection = get_connection()

    total_trips = connection.execute("""
        SELECT COUNT(*) AS total
        FROM trips
        WHERE user_id = ?
    """, (user_id,)).fetchone()["total"]

    recent_trips = connection.execute("""
        SELECT *
        FROM trips
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 5
    """, (user_id,)).fetchall()

    destinations = connection.execute("""
        SELECT COUNT(DISTINCT destination) AS total
        FROM trips
        WHERE user_id = ?
    """, (user_id,)).fetchone()["total"]

    connection.close()

    return {
        "total_trips": total_trips,
        "total_destinations": destinations,
        "recent_trips": recent_trips
    }


# Initialize database tables
create_user_table()
create_trip_table()
