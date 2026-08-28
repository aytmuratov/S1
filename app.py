import os
import json
import random
import hashlib
import hmac
from datetime import datetime, date, timedelta

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify,
)

import database as db

db.init_db()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-study-planner-2026")

app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

# Lightweight "AI" helpers (rule-based generator shown as an AI study assistant).
# No external API key required so the project runs out of the box.
SUBJECT_ICONS = ["📚", "🧮", "🔬", "🌍", "📝", "🎨", "💻", "🎵", "🏛️", "⚗️", "📐", "🗣️"]
COLORS = ["#6366f1", "#8b5cf6", "#ec4899", "#f59e0b", "#10b981", "#06b6d4", "#ef4444", "#f97316", "#14b8a6", "#a855f7"]
PRIORITIES = ["high", "medium", "low"]


def hash_password(password):
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 100000).hex()
    return f"{salt}${digest}"


def verify_password(password, stored):
    try:
        salt, digest = stored.split("$")
        test = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 100000).hex()
        return hmac.compare_digest(test, digest)
    except Exception:
        return False


@app.context_processor
def inject_defaults():
    today = date.today().isoformat()
    return {"today": today}


@app.before_request
def load_theme():
    session.setdefault("theme", "dark")


# ----------------------- Auth -----------------------
@app.route("/")
def home():
    return render_template("home.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        full_name = request.form.get("full_name", "").strip()

        if not username or not email or not password:
            flash("Please fill in all required fields.", "error")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
        elif password != confirm:
            flash("Passwords do not match.", "error")
        elif db.get_user_by_username(username):
            flash("Username already taken.", "error")
        elif db.get_user_by_email(email):
            flash("Email already registered.", "error")
        else:
            uid = db.create_user(username, email, hash_password(password), full_name)
            session["user_id"] = uid
            session["username"] = username
            session["theme"] = db.get_user(uid)["theme"]
            flash("Welcome! Your account has been created.", "success")
            return redirect(url_for("dashboard"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        identifier = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = db.get_user_by_username(identifier) or db.get_user_by_email(identifier)
        if user and verify_password(password, user["password_hash"]):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["theme"] = user["theme"]
            flash("Logged in successfully!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid credentials. Please try again.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


# ----------------------- Dashboard -----------------------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))
    uid = session["user_id"]
    user = db.get_user(uid)
    subjects = db.get_subjects(uid)
    homework = db.get_homework(uid)
    exams = db.get_exams(uid)
    sessions = db.get_sessions(uid, limit=10)

    total_minutes = db.get_total_minutes(uid)
    pending_count = sum(1 for h in homework if h["status"] == "pending")

    next_exam = None
    countdown = None
    for e in exams:
        try:
            days = (date.fromisoformat(e["exam_date"]) - date.today()).days
        except Exception:
            days = -1
        if days <= 3:
            next_exam = e
            countdown = days
            break

    recent_days = db.get_minutes_by_date(uid)

    return render_template(
        "dashboard.html",
        user=user,
        subjects=subjects,
        homework=homework,
        exams=exams,
        sessions=sessions,
        total_minutes=total_minutes,
        pending_count=pending_count,
        total_homework=len(homework),
        completed_homework=sum(1 for h in homework if h["status"] == "done"),
        total_exams=len(exams),
        next_exam=next_exam,
        countdown=countdown,
        recent_days=recent_days,
    )


# ----------------------- Subjects -----------------------
@app.route("/subjects")
def subjects():
    if "user_id" not in session:
        return redirect(url_for("login"))
    uid = session["user_id"]
    subjects = [dict(s) for s in db.get_subjects(uid)]
    homework = db.get_homework(uid)
    sc = db.get_minutes_by_subject(uid)
    stats = {}
    for row in sc:
        stats[row["name"]] = row["minutes"]
    for s in subjects:
        s["_minutes"] = stats.get(s["name"], 0)
        stat_hw = [h for h in homework if h["subject_id"] == s["id"]]
        s["_done_hw"] = sum(1 for h in stat_hw if h["status"] == "done")
        s["_total_hw"] = len(stat_hw)
    return render_template(
        "subjects.html",
        subjects=subjects,
        stats={s["id"]: s["_minutes"] for s in subjects},
        hw_map={s["id"]: [h for h in homework if h["subject_id"] == s["id"]] for s in subjects},
    )



@app.route("/subjects/add", methods=["POST"])
def add_subject():
    if "user_id" not in session:
        return redirect(url_for("login"))
    name = request.form.get("name", "").strip()
    if not name:
        flash("Subject name is required.", "error")
        return redirect(url_for("subjects"))
    icon = request.form.get("icon") or random.choice(SUBJECT_ICONS)
    color = request.form.get("color") or random.choice(COLORS)
    try:
        goal = int(request.form.get("goal_hours", 0))
    except ValueError:
        goal = 0
    priority = request.form.get("priority", "medium")
    db.add_subject(session["user_id"], name, icon, color, goal, priority)
    flash("Subject added!", "success")
    return redirect(url_for("subjects"))


@app.route("/subjects/edit/<int:sid>", methods=["POST"])
def edit_subject(sid):
    if "user_id" not in session:
        return redirect(url_for("login"))
    sub = db.get_subject(sid, session["user_id"])
    if not sub:
        flash("Subject not found.", "error")
        return redirect(url_for("subjects"))
    name = request.form.get("name", sub["name"]).strip() or sub["name"]
    icon = request.form.get("icon", sub["icon"])
    color = request.form.get("color", sub["color"])
    try:
        goal = int(request.form.get("goal_hours", sub["goal_hours"]))
    except ValueError:
        goal = sub["goal_hours"]
    priority = request.form.get("priority", sub["priority"])
    db.update_subject(sid, session["user_id"], name, icon, color, goal, priority)
    flash("Subject updated!", "success")
    return redirect(url_for("subjects"))


@app.route("/subjects/delete/<int:sid>")
def delete_subject(sid):
    if "user_id" not in session:
        return redirect(url_for("login"))
    db.delete_subject(sid, session["user_id"])
    flash("Subject deleted.", "success")
    return redirect(url_for("subjects"))


# ----------------------- Homework -----------------------
@app.route("/homework")
def homework():
    if "user_id" not in session:
        return redirect(url_for("login"))
    uid = session["user_id"]
    hw = db.get_homework(uid)
    subjects = db.get_subjects(uid)

    query = request.args.get("q", "").strip().lower()
    status = request.args.get("status", "")
    priority = request.args.get("priority", "")

    filtered = hw
    if query:
        filtered = [h for h in filtered if query in h["title"].lower() or query in (h["description"] or "").lower()]
    if status:
        filtered = [h for h in filtered if h["status"] == status]
    if priority:
        filtered = [h for h in filtered if h["priority"] == priority]

    return render_template(
        "homework.html",
        homework=filtered,
        all_homework=hw,
        subjects=subjects,
        query=query,
        status=status,
        priority=priority,
    )


@app.route("/homework/add", methods=["POST"])
def add_homework():
    if "user_id" not in session:
        return redirect(url_for("login"))
    title = request.form.get("title", "").strip()
    if not title:
        flash("Homework title is required.", "error")
        return redirect(url_for("homework"))
    subject_id = request.form.get("subject_id") or None
    if subject_id:
        subject_id = int(subject_id)
    description = request.form.get("description", "")
    due_date = request.form.get("due_date", "") or None
    priority = request.form.get("priority", "medium")
    db.add_homework(session["user_id"], subject_id, title, description, due_date, priority)
    flash("Homework added!", "success")
    return redirect(url_for("homework"))


@app.route("/homework/edit/<int:hid>", methods=["POST"])
def edit_homework(hid):
    if "user_id" not in session:
        return redirect(url_for("login"))
    h = db.get_homework_by_id(hid, session["user_id"])
    if not h:
        flash("Homework not found.", "error")
        return redirect(url_for("homework"))
    title = request.form.get("title", h["title"]).strip() or h["title"]
    subject_id = request.form.get("subject_id")
    if subject_id:
        subject_id = int(subject_id)
    else:
        subject_id = h["subject_id"]
    description = request.form.get("description", h["description"])
    due_date = request.form.get("due_date") or h["due_date"]
    priority = request.form.get("priority", h["priority"])
    status = request.form.get("status", h["status"])
    db.update_homework(hid, session["user_id"], subject_id, title, description, due_date, priority, status)
    flash("Homework updated!", "success")
    return redirect(url_for("homework"))


@app.route("/homework/status/<int:hid>/<status>")
def homework_status(hid, status):
    if "user_id" not in session:
        return redirect(url_for("login"))
    if status not in ("pending", "in_progress", "done"):
        status = "pending"
    db.set_homework_status(hid, session["user_id"], status)
    return redirect(request.referrer or url_for("homework"))


@app.route("/homework/delete/<int:hid>")
def delete_homework(hid):
    if "user_id" not in session:
        return redirect(url_for("login"))
    db.delete_homework(hid, session["user_id"])
    flash("Homework deleted.", "success")
    return redirect(request.referrer or url_for("homework"))


# ----------------------- Planner -----------------------
def _week_start(d=None):
    d = d or date.today()
    return d - timedelta(days=d.weekday())


@app.route("/planner")
def planner():
    if "user_id" not in session:
        return redirect(url_for("login"))
    uid = session["user_id"]
    subjects = db.get_subjects(uid)
    exams = db.get_exams(uid)

    # Build free-time slots for the next 7 days
    week = []
    start = _week_start()
    sessions = db.get_sessions(uid, limit=500)
    for i in range(7):
        day = start + timedelta(days=i)
        studied = sum(s["duration_minutes"] for s in sessions if s["date"] == day.isoformat())
        slots = [("09:00", "12:00"), ("14:00", "16:00"), ("19:00", "21:30")]
        week.append({"date": day.isoformat(), "studied": studied, "slots": slots})

    # Assign tasks heuristically (the "AI" scheduler)
    plan = []
    hw = db.get_homework(uid)
    pending = sorted(
        [h for h in hw if h["status"] != "done"],
        key=lambda x: x["due_date"] or "9999-12-31",
    )
    idx_subject = 0
    for day in week:
        planned = []
        available = 3 * 60 * 60  # 3 hours of free time in minutes
        for h in pending[:2]:
            subject_name = h["subject_name"] or "General"
            planned.append(
                {
                    "type": "homework",
                    "title": h["title"],
                    "subject": subject_name,
                    "subject_color": h["subject_color"] or "#6366f1",
                    "minutes": 45,
                }
            )
            available -= 45
        if available > 30 and idx_subject < len(subjects):
            sub = subjects[idx_subject % len(subjects)]
            planned.append(
                {
                    "type": "review",
                    "title": f"Review {sub['name']}",
                    "subject": sub["name"],
                    "subject_color": sub["color"],
                    "minutes": available,
                }
            )
            idx_subject += 1
        plan.append({"date": day["date"], "studied": day["studied"], "tasks": planned})

    exams_soon = [
        e for e in exams
        if (date.fromisoformat(e["exam_date"]) - date.today()).days <= 7
    ]

    return render_template("planner.html", week=plan, subjects=subjects, exams_soon=exams_soon)


# ----------------------- Exams -----------------------
@app.route("/exams")
def exams():
    if "user_id" not in session:
        return redirect(url_for("login"))
    uid = session["user_id"]
    exams = [dict(e) for e in db.get_exams(uid)]
    subjects = db.get_subjects(uid)
    for e in exams:
        try:
            e["_days"] = (date.fromisoformat(e["exam_date"]) - date.today()).days
        except Exception:
            e["_days"] = 0
    return render_template("exams.html", exams=exams, subjects=subjects)


@app.route("/exams/add", methods=["POST"])
def add_exam():
    if "user_id" not in session:
        return redirect(url_for("login"))
    title = request.form.get("title", "").strip()
    exam_date = request.form.get("exam_date", "")
    if not title or not exam_date:
        flash("Title and date are required.", "error")
        return redirect(url_for("exams"))
    subject_id = request.form.get("subject_id")
    subject_id = int(subject_id) if subject_id else None
    description = request.form.get("description", "")
    db.add_exam(session["user_id"], subject_id, title, exam_date, description)
    flash("Exam added!", "success")
    return redirect(url_for("exams"))


@app.route("/exams/edit/<int:eid>", methods=["POST"])
def edit_exam(eid):
    if "user_id" not in session:
        return redirect(url_for("login"))
    e = db.get_exam(eid, session["user_id"])
    if not e:
        flash("Exam not found.", "error")
        return redirect(url_for("exams"))
    title = request.form.get("title", e["title"]).strip() or e["title"]
    exam_date = request.form.get("exam_date") or e["exam_date"]
    subject_id = request.form.get("subject_id")
    subject_id = int(subject_id) if subject_id else e["subject_id"]
    description = request.form.get("description", e["description"])
    db.update_exam(eid, session["user_id"], subject_id, title, exam_date, description)
    flash("Exam updated!", "success")
    return redirect(url_for("exams"))


@app.route("/exams/delete/<int:eid>")
def delete_exam(eid):
    if "user_id" not in session:
        return redirect(url_for("login"))
    db.delete_exam(eid, session["user_id"])
    flash("Exam deleted.", "success")
    return redirect(url_for("exams"))


# ----------------------- Progress / Statistics -----------------------
@app.route("/progress")
def progress():
    if "user_id" not in session:
        return redirect(url_for("login"))
    uid = session["user_id"]
    user = db.get_user(uid)
    total_minutes = db.get_total_minutes(uid)
    by_subject = db.get_minutes_by_subject(uid)
    by_date = db.get_minutes_by_date(uid)

    daily_goal = user["daily_goal_minutes"] or 120
    days_active = len(by_date)
    avg = round(total_minutes / days_active) if days_active else 0
    goal_hits = sum(1 for r in by_date if r["minutes"] >= daily_goal)

    # Completion rate
    hw = db.get_homework(uid)
    completion = round((sum(1 for h in hw if h["status"] == "done") / len(hw)) * 100) if hw else 0

    # Streak
    streak = 0
    sessions_by_day = {r["date"]: r["minutes"] for r in by_date}
    d = date.today()
    if d.isoformat() not in sessions_by_day:
        d -= timedelta(days=1)
    while d.isoformat() in sessions_by_day and sessions_by_day[d.isoformat()] > 0:
        streak += 1
        d -= timedelta(days=1)

    labels = [r["date"] for r in by_date[-7:]]
    values = [r["minutes"] for r in by_date[-7:]]

    return render_template(
        "progress.html",
        user=user,
        subjects=db.get_subjects(uid),
        sessions=db.get_sessions(uid, limit=20),
        total_minutes=total_minutes,
        by_subject=by_subject,
        by_date=by_date,
        daily_goal=daily_goal,
        days_active=days_active,
        avg=avg,
        goal_hits=goal_hits,
        completion=completion,
        streak=streak,
        labels=labels,
        values=values,
    )


@app.route("/stats/data")
def stats_data():
    if "user_id" not in session:
        return jsonify({"error": "unauthorized"}), 401
    uid = session["user_id"]
    by_subject = db.get_minutes_by_subject(uid)
    by_date = db.get_minutes_by_date(uid)
    hw = db.get_homework(uid)
    return jsonify(
        {
            "by_subject": [dict(r) for r in by_subject],
            "by_date": [dict(r) for r in by_date],
            "hw_total": len(hw),
            "hw_done": sum(1 for h in hw if h["status"] == "done"),
        }
    )


@app.route("/sessions/log", methods=["POST"])
def log_session():
    if "user_id" not in session:
        return redirect(url_for("login"))
    subject_id = request.form.get("subject_id")
    subject_id = int(subject_id) if subject_id else None
    sdate = request.form.get("date", date.today().isoformat())
    try:
        minutes = int(request.form.get("minutes", 0))
    except ValueError:
        minutes = 0
    notes = request.form.get("notes", "")
    if minutes > 0:
        db.log_study_session(session["user_id"], subject_id, sdate, minutes, notes)
        flash("Study session logged!", "success")
    else:
        flash("Please enter a duration greater than 0.", "error")
    return redirect(url_for("progress"))


@app.route("/sessions/delete/<int:sid>")
def delete_session(sid):
    if "user_id" not in session:
        return redirect(url_for("login"))
    db.delete_session(sid, session["user_id"])
    flash("Session deleted.", "success")
    return redirect(url_for("progress"))


# ----------------------- AI Assistant -----------------------
@app.route("/assistant")
def assistant():
    if "user_id" not in session:
        return redirect(url_for("login"))
    uid = session["user_id"]
    subjects = db.get_subjects(uid)
    return render_template("assistant.html", subjects=subjects)


@app.route("/assistant/generate", methods=["POST"])
def assistant_generate():
    if "user_id" not in session:
        return jsonify({"error": "unauthorized"}), 401
    uid = session["user_id"]
    goal = request.form.get("goal", "").strip() or "Improve my grades"
    free_hours = request.form.get("free_hours", "2")
    try:
        free_hours = int(free_hours)
    except ValueError:
        free_hours = 2
    focus_subjects = request.form.getlist("subjects")

    subjects = db.get_subjects(uid)
    if focus_subjects:
        chosen = [s for s in subjects if str(s["id"]) in focus_subjects]
    else:
        chosen = subjects

    if not chosen:
        chosen = [{"id": None, "name": "General", "color": "#6366f1", "icon": "📖", "goal_hours": 0, "priority": "medium"}]

    plan = {"goal": goal, "summary": "", "days": [], "tips": []}

    # Distribute free hours across the subjects over the week
    total_slots = 7 * free_hours
    per_subject = max(1, total_slots // len(chosen))

    for day_offset in range(7):
        day = date.today() + timedelta(days=day_offset)
        day_name = day.strftime("%A")
        items = []
        for sub in chosen:
            sessions_per_day = max(1, round(per_subject / 4))
            for _ in range(sessions_per_day):
                minutes = random.choice([30, 45, 60])
                items.append(
                    {
                        "subject": sub["name"],
                        "subject_color": sub["color"],
                        "subject_icon": sub["icon"],
                        "minutes": minutes,
                        "activity": random.choice(
                            ["Review notes", "Practice problems", "Active recall quiz", "Summarize chapter"]
                        ),
                    }
                )
        plan["days"].append({"date": day.isoformat(), "day": day_name, "items": items})

    plan["summary"] = (
        f"I've designed a personalized {len(plan['days'])}-day plan to help you '{goal}'. "
        f"With about {free_hours} free hours per day, you'll focus on "
        f"{', '.join(s['name'] for s in chosen)} using short, high-impact sessions."
    )

    plan["tips"] = [
        "Use the Pomodoro technique: 25 minutes of focus, 5 minutes of rest.",
        "Active recall beats re-reading. Quiz yourself after each session.",
        "Space out reviews over multiple days to strengthen long-term memory.",
        "Keep a distraction-free environment while studying.",
        "Sleep well — it's when your brain consolidates what you learned.",
    ]

    db.save_plan(uid, json.dumps(plan, ensure_ascii=False))
    return jsonify(plan)


# ----------------------- Profile -----------------------
@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "user_id" not in session:
        return redirect(url_for("login"))
    uid = session["user_id"]
    user = db.get_user(uid)
    if request.method == "POST":
        full_name = request.form.get("full_name", user["full_name"] or "")
        bio = request.form.get("bio", user["bio"] or "")
        start_date = request.form.get("start_date", user["start_date"] or "")
        try:
            daily_goal = int(request.form.get("daily_goal_minutes", user["daily_goal_minutes"]))
        except ValueError:
            daily_goal = user["daily_goal_minutes"]
        db.update_profile(uid, full_name, bio, start_date, daily_goal)
        flash("Profile updated!", "success")
        return redirect(url_for("profile"))
    return render_template("profile.html", user=user)


@app.route("/theme/<theme>")
def set_theme(theme):
    theme = "dark" if theme != "dark" else "light"
    session["theme"] = theme
    if "user_id" in session:
        db.set_theme(session["user_id"], theme)
    return redirect(request.referrer or url_for("home"))


if __name__ == "__main__":
    db.init_db()
    app.run(debug=True)
