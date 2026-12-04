
from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    redirect,
    url_for,
    flash
)

from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    logout_user,
    login_required,
    current_user
)

from google import genai
from dotenv import load_dotenv

from auth_database import (
    register_user,
    get_user_by_email,
    get_user_by_id,
    verify_password,
    change_user_password
)

from database import (
    save_trip,
    get_user_trips,
    get_trip_by_id,
    delete_trip,
    get_dashboard_stats
)

import os
import json
import logging
import re


# Load environment variables
load_dotenv()

app = Flask(__name__)

app.config["SECRET_KEY"] = (
    os.getenv("FLASK_SECRET_KEY") or os.urandom(32)
)

app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

logging.basicConfig(level=logging.INFO)


# Gemini AI configuration
API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-2.5-flash"
)

client = genai.Client(api_key=API_KEY) if API_KEY else None


# Flask Login configuration
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.session_protection = "strong"


# User class
class User(UserMixin):

    def __init__(self, user_data):
        self.id = str(user_data["id"])
        self.username = user_data["username"]
        self.email = user_data["email"]


@login_manager.user_loader
def load_user(user_id):

    try:
        user_data = get_user_by_id(int(user_id))

        if user_data:
            return User(user_data)

        return None

    except (ValueError, TypeError):
        return None


# Handle unauthorized access
@login_manager.unauthorized_handler
def unauthorized():

    if request.path == "/generate-trip":
        return jsonify({
            "success": False,
            "message": "Please log in to continue."
        }), 401

    return redirect(url_for("login"))


# --------------------------------
# HOME PAGE
# --------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# --------------------------------
# ABOUT PAGE
# --------------------------------

@app.route("/about")
def about():
    return render_template("about.html")


# --------------------------------
# CONTACT PAGE
# --------------------------------

@app.route("/contact")
def contact():
    return render_template("contact.html")


# --------------------------------
# USER REGISTRATION
# --------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        if not username or not email or not password:
            flash("Please fill in all fields.", "error")
            return redirect(url_for("register"))

        if len(username) > 50:
            flash("Username must be 50 characters or fewer.", "error")
            return redirect(url_for("register"))

        if not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email
        ):
            flash("Please enter a valid email address.", "error")
            return redirect(url_for("register"))

        if len(password) < 8 or len(password) > 128:
            flash("Password must contain 8 to 128 characters.", "error")
            return redirect(url_for("register"))

        success = register_user(
            username,
            email,
            password
        )

        if success:

            user_data = get_user_by_email(email)
            login_user(User(user_data))

            flash("Account created successfully!", "success")
            return redirect(url_for("home"))

        flash("This email is already registered.", "error")
        return redirect(url_for("register"))

    return render_template("register.html")


# --------------------------------
# USER LOGIN
# --------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        user_data = get_user_by_email(email)

        if user_data and verify_password(
            user_data,
            password
        ):

            login_user(User(user_data))

            flash("Login successful!", "success")
            return redirect(url_for("home"))

        flash("Incorrect email or password.", "error")
        return redirect(url_for("login"))

    return render_template("login.html")


# --------------------------------
# USER LOGOUT
# --------------------------------

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("You have been logged out.", "success")

    return redirect(url_for("login"))


# --------------------------------
# GENERATE TRAVEL ITINERARY
# --------------------------------

@app.route("/generate-trip", methods=["POST"])
@login_required
def generate_trip():

    try:

        data = request.get_json(silent=True) or {}

        if not isinstance(data, dict):
            return jsonify({
                "success": False,
                "message": "Invalid request."
            }), 400

        destination = str(
            data.get("destination", "")
        ).strip()

        interests = data.get("interests", [])

        travel_style = str(
            data.get("travel_style", "Balanced")
        ).strip()

        try:
            budget = float(data.get("budget", 0))
            duration = int(data.get("duration", 0))
        except (ValueError, TypeError):
            return jsonify({
                "success": False,
                "message": "Enter a valid budget and trip duration."
            }), 400

        allowed_styles = [
            "Budget",
            "Balanced",
            "Luxury",
            "Adventure",
            "Relaxed"
        ]

        allowed_interests = [
            "Adventure",
            "Food",
            "Nature",
            "History",
            "Shopping",
            "Culture",
            "Beaches",
            "Photography"
        ]

        if not destination or len(destination) > 100:
            return jsonify({
                "success": False,
                "message": "Enter a valid destination."
            }), 400

        if budget <= 0 or budget > 100000000:
            return jsonify({
                "success": False,
                "message": "Enter a valid trip budget."
            }), 400

        if duration < 1 or duration > 30:
            return jsonify({
                "success": False,
                "message": "Trip duration must be between 1 and 30 days."
            }), 400

        if not isinstance(interests, list):
            return jsonify({
                "success": False,
                "message": "Invalid travel interests."
            }), 400

        interests = [
            item for item in interests
            if isinstance(item, str) and item in allowed_interests
        ]

        if travel_style not in allowed_styles:
            travel_style = "Balanced"

        if not client:
            return jsonify({
                "success": False,
                "message": "Gemini API key is missing. Check your .env file."
            }), 500

        prompt = f"""
You are TripPlanner AI, an experienced travel itinerary planner.

Create a practical travel itinerary using these details:

Destination: {destination}
Total budget: {budget}
Trip duration: {duration} days
Interests: {", ".join(interests) if interests else "General sightseeing"}
Travel style: {travel_style}

Requirements:
- Create exactly {duration} days of itinerary.
- Include morning, afternoon and evening activities.
- Suggest places to visit.
- Suggest suitable food options.
- Give approximate daily expenses.
- Keep the total estimated expenses within the user's budget where practical.
- Do not invent exact opening hours or guarantee availability.
- Mention when prices, transport or local information need verification.
- Keep suggestions suitable for a general audience.

Return valid JSON with this structure:

{{
    "trip_title": "Trip title",
    "destination": "{destination}",
    "overview": "Short trip overview",
    "estimated_total_cost": 0,
    "currency": "INR",
    "days": [
        {{
            "day": 1,
            "title": "Day title",
            "morning": "Morning activity",
            "afternoon": "Afternoon activity",
            "evening": "Evening activity",
            "food": "Food suggestions",
            "estimated_cost": 0
        }}
    ],
    "travel_tips": [
        "Travel tip 1",
        "Travel tip 2"
    ]
}}
"""

        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config={
                "response_mime_type": "application/json"
            }
        )

        if not response.text:
            raise ValueError("Empty AI response.")

        itinerary = json.loads(response.text)

        days = itinerary.get("days", [])

        if not isinstance(days, list) or len(days) != duration:
            raise ValueError("AI returned an incomplete itinerary.")

        save_trip(
            current_user.id,
            destination,
            budget,
            duration,
            interests,
            travel_style,
            itinerary
        )

        return jsonify({
            "success": True,
            "itinerary": itinerary
        })

    except json.JSONDecodeError:

        return jsonify({
            "success": False,
            "message": "Invalid AI response. Please try again."
        }), 500

    except Exception:

        app.logger.exception("Trip generation error")

        return jsonify({
            "success": False,
            "message": "Trip generation failed. Check your API configuration and try again."
        }), 500


# --------------------------------
# TRIP HISTORY
# --------------------------------

@app.route("/history")
@login_required
def history():

    trips = get_user_trips(current_user.id)

    trip_data = []

    for trip in trips:

        try:
            interests = json.loads(trip["interests"])
        except (ValueError, TypeError):
            interests = []

        try:
            itinerary = json.loads(trip["itinerary"])
        except (ValueError, TypeError):
            itinerary = {}

        trip_data.append({
            "id": trip["id"],
            "destination": trip["destination"],
            "budget": trip["budget"],
            "duration": trip["duration"],
            "interests": interests,
            "travel_style": trip["travel_style"],
            "itinerary": itinerary,
            "created_at": trip["created_at"]
        })

    return render_template(
        "history.html",
        trips=trip_data
    )


# --------------------------------
# VIEW SAVED TRIP
# --------------------------------

@app.route("/trip/<int:trip_id>")
@login_required
def view_trip(trip_id):

    trip = get_trip_by_id(
        trip_id,
        current_user.id
    )

    if not trip:
        flash("Trip not found.", "error")
        return redirect(url_for("history"))

    try:
        itinerary = json.loads(trip["itinerary"])
    except (ValueError, TypeError):
        itinerary = {}

    return render_template(
        "trip_details.html",
        trip=trip,
        itinerary=itinerary
    )


# --------------------------------
# DELETE SAVED TRIP
# --------------------------------

@app.route(
    "/delete-trip/<int:trip_id>",
    methods=["POST"]
)
@login_required
def remove_trip(trip_id):

    deleted = delete_trip(
        trip_id,
        current_user.id
    )

    if not deleted:
        flash("Trip not found.", "error")
        return redirect(url_for("history"))

    flash("Trip deleted successfully!", "success")

    return redirect(url_for("history"))


# --------------------------------
# DASHBOARD
# --------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    stats = get_dashboard_stats(
        current_user.id
    )

    return render_template(
        "dashboard.html",
        stats=stats
    )


# --------------------------------
# USER PROFILE
# --------------------------------

@app.route("/profile")
@login_required
def profile():

    user_data = get_user_by_id(
        int(current_user.id)
    )

    stats = get_dashboard_stats(
        current_user.id
    )

    return render_template(
        "profile.html",
        user=user_data,
        stats=stats
    )


# --------------------------------
# CHANGE PASSWORD
# --------------------------------

@app.route(
    "/change-password",
    methods=["GET", "POST"]
)
@login_required
def change_password():

    if request.method == "POST":

        current_password = request.form.get(
            "current_password", ""
        )

        new_password = request.form.get(
            "new_password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not current_password or not new_password or not confirm_password:
            flash("Please fill in all fields.", "error")
            return redirect(url_for("change_password"))

        if len(new_password) < 8 or len(new_password) > 128:
            flash("New password must contain 8 to 128 characters.", "error")
            return redirect(url_for("change_password"))

        if new_password != confirm_password:
            flash("New passwords do not match.", "error")
            return redirect(url_for("change_password"))

        if current_password == new_password:
            flash("Choose a different password.", "error")
            return redirect(url_for("change_password"))

        success = change_user_password(
            int(current_user.id),
            current_password,
            new_password
        )

        if success:
            flash("Password changed successfully!", "success")
            return redirect(url_for("profile"))

        flash("Your current password is incorrect.", "error")
        return redirect(url_for("change_password"))

    return render_template("change_password.html")


# --------------------------------
# RUN APPLICATION
# --------------------------------

if __name__ == "__main__":
    app.run(debug=True)
