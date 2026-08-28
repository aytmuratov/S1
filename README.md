# 🎓 AI Study Planner

A complete, modern web application built with **Python Flask**, **HTML**, **CSS**, **JavaScript** and **SQLite** that helps students organize their studies, track progress and get AI-generated personalized study plans.

## ✨ Features

- 🏠 **Beautiful modern homepage** with animations
- 🔐 **Login and registration** (secure password hashing with PBKDF2)
- 📊 **Student dashboard** with overview cards and recent activity
- 📚 **Manage subjects** – add, edit and delete
- 📝 **Manage homework** – add, edit, delete and change status
- ✅ **Search and filtering** for homework (by keyword, status, priority)
- 📅 **Daily and weekly study planner** with automatically scheduled tasks
- ⏰ **Exam countdown** timers
- 📈 **Progress tracking** with visual charts (per-subject and daily trends)
- 🧠 **AI Study Assistant** – generates personalized study plans based on your subjects, free time and goals
- 👤 **User profile** editing
- 🌙 **Dark / light mode** toggle (persisted per user)
- 📱 **Fully responsive** for PC, tablet and mobile
- 🎨 Modern cards, animations and a polished UI

## 🗂️ Project Structure

```
study-planner/
├── app.py            # Flask application (routes, auth, AI assistant)
├── database.py       # SQLite schema and data-access helpers
├── requirements.txt  # Python dependencies
├── README.md
├── templates/        # HTML templates (Jinja2)
│   ├── base.html
│   ├── home.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── subjects.html
│   ├── homework.html
│   ├── planner.html
│   ├── exams.html
│   ├── progress.html
│   ├── assistant.html
│   └── profile.html
└── static/
    ├── css/style.css
    └── js/main.js
```

## 🚀 Installation

### 1. Install Python

Make sure you have **Python 3.8+** installed. Check with:

```bash
python --version
```

### 2. Install dependencies

From inside the project folder:

```bash
pip install -r requirements.txt
```

Or install Flask directly:

```bash
pip install flask
```

### 3. Run the app

```bash
python app.py
```

> On some systems the command is `py app.py` (Windows Python launcher) or `python3 app.py` (macOS/Linux).

The database file `study_planner.db` is created automatically on first run.

### 4. Open the website

Navigate to: **http://127.0.0.1:5000**

Then **register a new account** and start planning your studies.

## 🧠 How the AI Assistant works

The AI Study Assistant is a built-in rule-based plan generator that:

1. Takes your **goal**, **available free hours per day** and chosen **subjects**
2. Generates a personalized 7-day study plan
3. Distributes your time across subjects using research-backed study techniques (active recall, Pomodoro, spaced repetition)
4. Outputs a clean plan with tips — no external API keys required

## 🔒 Security notes

- Passwords are hashed with **PBKDF2-SHA256** (never stored in plain text)
- All database queries use **parameterized statements** (SQL injection safe)
- Change the secret key via the `SECRET_KEY` environment variable for production
