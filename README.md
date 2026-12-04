# TripPlanner AI – Smart Travel Planning Website

## 1. Project Overview

TripPlanner AI is an AI-powered travel planning web application that helps users generate personalized travel itineraries based on their destination, budget, travel duration, interests, and travel style.

The application uses Google's Gemini AI to generate travel suggestions and Flask to manage the website's backend operations.

## 2. Objectives

- Generate personalized travel itineraries.
- Help users plan trips according to their budgets.
- Provide day-wise travel suggestions.
- Allow users to register and securely log in.
- Save and manage previously generated trips.
- Provide a simple and user-friendly interface.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| HTML | Website structure |
| CSS | Website styling |
| JavaScript | Frontend interactions |
| SQLite | Database |
| Google Gemini API | AI itinerary generation |
| Flask-Login | User authentication |

## 4. Main Features

1. User Registration and Login
2. AI-Based Trip Generation
3. Destination Selection
4. Budget-Based Travel Planning
5. Travel Duration Selection
6. Interest-Based Recommendations
7. Day-Wise Itinerary
8. Trip History
9. Dashboard
10. User Profile
11. Password Management
12. Trip Deletion

## 5. Database

The application uses SQLite.

Database file: `tripplanner.db`

### Users Table
- id
- username
- email
- password
- created_at

### Trips Table
- id
- user_id
- destination
- budget
- duration
- interests
- travel_style
- itinerary
- created_at

Passwords are stored as password hashes rather than plain text.

## 6. Project Folder Structure

```text
TripPlannerAI/
│
├── app.py
├── database.py
├── auth_database.py
├── .env
├── .gitignore
├── README.md
├── tripplanner.db
│
├── templates/
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── about.html
│   ├── contact.html
│   ├── history.html
│   ├── trip_details.html
│   ├── dashboard.html
│   ├── profile.html
│   └── change_password.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── script.js
│   └── favicon.svg
│
└── venv/
```

## 7. Installation and Execution

### Step 1: Navigate to the project folder

```bash
cd ~/Downloads/TripPlannerAI
```

### Step 2: Activate the virtual environment

```bash
source venv/bin/activate
```

### Step 3: Install dependencies

```bash
pip install flask google-genai python-dotenv flask-login werkzeug
```

### Step 4: Configure environment variables

Create a `.env` file and configure your Gemini API key and Flask secret key privately.

### Step 5: Run the application

```bash
python3 app.py
```

### Step 6: Open the website

```text
http://127.0.0.1:5000
```

## 8. Future Enhancements

- Interactive maps and route suggestions.
- Weather information for destinations.
- Hotel and transportation recommendations.
- Export itinerary as PDF.
- Multi-language support.
- Improved trip cost estimation.

## 9. Conclusion

TripPlanner AI demonstrates how artificial intelligence can be integrated with web development to simplify travel planning. It combines user authentication, database management, and AI-generated travel suggestions in one web application.

**Project Name:** TripPlanner AI  
**Project Type:** AI-Based Web Application  
**Purpose:** Smart and Personalized Travel Planning
