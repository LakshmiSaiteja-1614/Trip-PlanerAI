
import os
import json
import logging
import re
import time

from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, flash
)

from flask_login import (
    LoginManager, UserMixin, login_user,
    logout_user, login_required, current_user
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


# ==================================
# CONFIGURATION
# ==================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

load_dotenv(
    os.path.join(BASE_DIR, ".env"),
    override=True
)

app = Flask(__name__)

app.config["SECRET_KEY"] = (
    os.getenv("FLASK_SECRET_KEY") or os.urandom(32)
)

app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

logging.basicConfig(level=logging.INFO)
app.logger.setLevel(logging.INFO)


# ==================================
# GEMINI CONFIGURATION
# ==================================

API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-2.5-flash"
).strip()

client = genai.Client(api_key=API_KEY) if API_KEY else None

app.logger.info("Gemini API key loaded: %s", bool(API_KEY))
app.logger.info("Gemini model: %s", GEMINI_MODEL)


# ==================================
# GEMINI RETRY FUNCTION
# ==================================

def generate_gemini_response(prompt):

    if not client:
        raise ValueError("Gemini API key is missing.")

    for attempt in range(3):

        try:

            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                    "temperature": 0.4
                }
            )

            return response

        except Exception as error:

            error_text = str(error)
            error_code = getattr(error, "code", None)

            is_overloaded = (
                error_code == 503
                or "503" in error_text
                or "UNAVAILABLE" in error_text.upper()
            )

            if not is_overloaded or attempt == 2:
                raise

            wait_time = 2 ** (attempt + 1)

            app.logger.warning(
                "Gemini is temporarily unavailable. "
                "Retry %s of 3 in %s seconds.",
                attempt + 1,
                wait_time
            )

            time.sleep(wait_time)

    raise RuntimeError("Gemini could not generate a response.")


# ==================================
# JSON PARSER
# ==================================

def parse_gemini_json(response):

    raw_text = response.text

    if not raw_text:
        raise ValueError("Gemini returned an empty response.")

    raw_text = raw_text.strip()

    raw_text = re.sub(
        r"^\s*```(?:json)?\s*",
        "",
        raw_text,
        flags=re.IGNORECASE
    )

    raw_text = re.sub(
        r"\s*```\s*$",
        "",
        raw_text
    )

    start = raw_text.find("{")
    end = raw_text.rfind("}")

    if start == -1 or end == -1 or end < start:
        raise ValueError("No valid JSON object found in Gemini response.")

    raw_text = raw_text[start:end + 1]

    try:
        itinerary = json.loads(raw_text)

    except json.JSONDecodeError as error:

        app.logger.error("JSON parsing error: %s", error)
        app.logger.error("Gemini response: %s", raw_text[:3000])

        raise ValueError("Gemini returned invalid JSON.") from error

    if not isinstance(itinerary, dict):
        raise ValueError("Gemini response must be a JSON object.")

    return itinerary


# ==================================
# FLASK LOGIN
# ==================================

login_manager = LoginManager()

login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.session_protection = "strong"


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


@login_manager.unauthorized_handler
def unauthorized():

    if request.path == "/generate-trip":

        return jsonify({
            "success": False,
            "message": "Please log in to continue."
        }), 401

    return redirect(url_for("login"))


# ==================================
# HOME
# ==================================

@app.route("/")
def home():
    return render_template("index.html")


# ==================================
# ABOUT
# ==================================

@app.route("/about")
def about():
    return render_template("about.html")


# ==================================
# CONTACT
# ==================================

@app.route("/contact")
def contact():
    return render_template("contact.html")


# ==================================
# REGISTER
# ==================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not username or not email or not password:
            flash("Please fill in all fields.", "error")
            return redirect(url_for("register"))

        if len(username) > 50:
            flash("Username must be 50 characters or fewer.", "error")
            return redirect(url_for("register"))

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Please enter a valid email address.", "error")
            return redirect(url_for("register"))

        if len(password) < 8 or len(password) > 128:
            flash("Password must contain 8 to 128 characters.", "error")
            return redirect(url_for("register"))

        success = register_user(username, email, password)

        if success:

            user_data = get_user_by_email(email)
            login_user(User(user_data))

            flash("Account created successfully!", "success")

            return redirect(url_for("home"))

        flash("This email is already registered.", "error")
        return redirect(url_for("register"))

    return render_template("register.html")


# ==================================
# LOGIN
# ==================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user_data = get_user_by_email(email)

        if user_data and verify_password(user_data, password):

            login_user(User(user_data))

            flash("Login successful!", "success")

            return redirect(url_for("home"))

        flash("Incorrect email or password.", "error")
        return redirect(url_for("login"))

    return render_template("login.html")


# ==================================
# LOGOUT
# ==================================

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("You have been logged out.", "success")

    return redirect(url_for("login"))


# ==================================
# GENERATE TRIP
# ==================================

@app.route("/generate-trip", methods=["POST"])
@login_required
def generate_trip():

    try:

        data = request.get_json(silent=True)

        if not isinstance(data, dict):

            return jsonify({
                "success": False,
                "message": "Invalid JSON request. Please try again."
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
            if isinstance(item, str)
            and item in allowed_interests
        ]

        if travel_style not in allowed_styles:
            travel_style = "Balanced"

        if not client:

            return jsonify({
                "success": False,
                "message": "Gemini API key is missing. Check your .env file."
            }), 500

        # ==================================
        # GEMINI PROMPT
        # ==================================

        prompt = f"""
You are TripPlanner AI, a professional travel itinerary planner.

Create a detailed and practical travel itinerary.

TRAVEL DETAILS:

Destination: {destination}
Total budget: {budget} INR
Trip duration: {duration} days
Interests: {", ".join(interests) if interests else "General sightseeing"}
Travel style: {travel_style}

IMPORTANT REQUIREMENTS:

1. Generate exactly {duration} days.
2. Include morning, afternoon and evening activities.
3. Suggest places to visit.
4. Suggest suitable food options.
5. Give approximate daily expenses in INR.
6. Keep expenses within the provided budget where practical.
7. Do not guarantee opening hours or availability.
8. Give useful travel tips.
9. Return ONLY valid JSON.
10. Do not include Markdown formatting.
11. Do not include explanations outside the JSON.

Use exactly this JSON structure:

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

Generate exactly {duration} day objects in the days array.
All values must use the correct JSON data types.
"""

        # ==================================
        # CALL GEMINI WITH RETRIES
        # ==================================

        response = generate_gemini_response(prompt)

        # ==================================
        # PARSE RESPONSE
        # ==================================

        itinerary = parse_gemini_json(response)

        # ==================================
        # VALIDATE ITINERARY
        # ==================================

        days = itinerary.get("days")

        if not isinstance(days, list):
            raise ValueError("The itinerary days field is missing or invalid.")

        if len(days) != duration:
            raise ValueError(
                f"Expected {duration} days but received {len(days)}."
            )

        required_fields = [
            "day",
            "title",
            "morning",
            "afternoon",
            "evening",
            "food",
            "estimated_cost"
        ]

        for index, day in enumerate(days, start=1):

            if not isinstance(day, dict):
                raise ValueError(f"Day {index} is invalid.")

            for field in required_fields:

                if field not in day:
                    raise ValueError(
                        f"Day {index} is missing {field}."
                    )

        itinerary.setdefault("trip_title", f"{destination} Trip")
        itinerary.setdefault("destination", destination)
        itinerary.setdefault("overview", "")
        itinerary.setdefault("estimated_total_cost", 0)
        itinerary.setdefault("currency", "INR")
        itinerary.setdefault("travel_tips", [])

        if not isinstance(itinerary["travel_tips"], list):
            itinerary["travel_tips"] = []

        # ==================================
        # SAVE TRIP
        # ==================================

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
            "message": "Trip generated successfully!",
            "itinerary": itinerary
        }), 200

    except json.JSONDecodeError:

        app.logger.exception("Gemini JSON decoding failed.")

        return jsonify({
            "success": False,
            "message": "The AI returned invalid JSON. Please try again."
        }), 500

    except ValueError as error:

        app.logger.exception("Invalid itinerary response.")

        return jsonify({
            "success": False,
            "message": str(error)
        }), 500

    except Exception as error:

        app.logger.exception("Trip generation error.")

        return jsonify({
            "success": False,
            "message": "Trip generation failed: " + str(error)
        }), 500


# ==================================
# TRIP HISTORY
# ==================================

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

    return render_template("history.html", trips=trip_data)


# ==================================
# VIEW SAVED TRIP
# ==================================

@app.route("/trip/<int:trip_id>")
@login_required
def view_trip(trip_id):

    trip = get_trip_by_id(trip_id, current_user.id)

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


# ==================================
# DELETE TRIP
# ==================================

@app.route("/delete-trip/<int:trip_id>", methods=["POST"])
@login_required
def remove_trip(trip_id):

    deleted = delete_trip(trip_id, current_user.id)

    if not deleted:

        flash("Trip not found.", "error")

        return redirect(url_for("history"))

    flash("Trip deleted successfully!", "success")

    return redirect(url_for("history"))


# ==================================
# DASHBOARD
# ==================================

@app.route("/dashboard")
@login_required
def dashboard():

    stats = get_dashboard_stats(current_user.id)

    return render_template("dashboard.html", stats=stats)


# ==================================
# PROFILE
# ==================================

@app.route("/profile")
@login_required
def profile():

    user_data = get_user_by_id(int(current_user.id))

    stats = get_dashboard_stats(current_user.id)

    return render_template(
        "profile.html",
        user=user_data,
        stats=stats
    )


# ==================================
# CHANGE PASSWORD
# ==================================

@app.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():

    if request.method == "POST":

        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not current_password or not new_password or not confirm_password:

            flash("Please fill in all fields.", "error")

            return redirect(url_for("change_password"))

        if len(new_password) < 8 or len(new_password) > 128:

            flash(
                "New password must contain 8 to 128 characters.",
                "error"
            )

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


# ==================================
# HEALTH CHECK
# ==================================

@app.route("/health")
def health():

    return jsonify({
        "success": True,
        "message": "TripPlanner AI server is running.",
        "gemini_configured": bool(client),
        "model": GEMINI_MODEL
    })


# ==================================
# RUN APPLICATION
# ==================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
