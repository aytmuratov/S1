import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "study_planner.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            bio TEXT DEFAULT '',
            start_date TEXT DEFAULT '',
            daily_goal_minutes INTEGER DEFAULT 120,
            theme TEXT DEFAULT 'dark',
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            icon TEXT DEFAULT '📚',
            color TEXT DEFAULT '#6366f1',
            goal_hours INTEGER DEFAULT 0,
            priority TEXT DEFAULT 'medium',
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS homework (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            subject_id INTEGER,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            due_date TEXT,
            priority TEXT DEFAULT 'medium',
            status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS study_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            subject_id INTEGER,
            date TEXT NOT NULL,
            duration_minutes INTEGER DEFAULT 0,
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS exams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            subject_id INTEGER,
            title TEXT NOT NULL,
            exam_date TEXT NOT NULL,
            description TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS study_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            plan_json TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """
    )

    conn.commit()
    conn.close()


def create_user(username, email, password_hash, full_name=""):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO users (username, email, password_hash, full_name) VALUES (?,?,?,?)",
        (username, email, password_hash, full_name),
    )
    conn.commit()
    user_id = cur.lastrowid
    conn.close()
    return user_id


def get_user_by_username(username):
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return row


def get_user_by_email(email):
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    return row


def get_user(user_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return row


def update_profile(user_id, full_name, bio, start_date, daily_goal_minutes):
    conn = get_connection()
    conn.execute(
        "UPDATE users SET full_name=?, bio=?, start_date=?, daily_goal_minutes=? WHERE id=?",
        (full_name, bio, start_date, daily_goal_minutes, user_id),
    )
    conn.commit()
    conn.close()


def set_theme(user_id, theme):
    conn = get_connection()
    conn.execute("UPDATE users SET theme=? WHERE id=?", (theme, user_id))
    conn.commit()
    conn.close()


# ----------------------- Subjects -----------------------
def add_subject(user_id, name, icon, color, goal_hours, priority):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO subjects (user_id, name, icon, color, goal_hours, priority) VALUES (?,?,?,?,?,?)",
        (user_id, name, icon, color, goal_hours, priority),
    )
    conn.commit()
    cid = cur.lastrowid
    conn.close()
    return cid


def get_subjects(user_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM subjects WHERE user_id = ? ORDER BY priority, name", (user_id,)
    ).fetchall()
    conn.close()
    return rows


def get_subject(subject_id, user_id):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM subjects WHERE id = ? AND user_id = ?", (subject_id, user_id)
    ).fetchone()
    conn.close()
    return row


def update_subject(subject_id, user_id, name, icon, color, goal_hours, priority):
    conn = get_connection()
    conn.execute(
        "UPDATE subjects SET name=?, icon=?, color=?, goal_hours=?, priority=? WHERE id=? AND user_id=?",
        (name, icon, color, goal_hours, priority, subject_id, user_id),
    )
    conn.commit()
    conn.close()


def delete_subject(subject_id, user_id):
    conn = get_connection()
    conn.execute(
        "DELETE FROM subjects WHERE id = ? AND user_id = ?", (subject_id, user_id)
    )
    conn.commit()
    conn.close()


# ----------------------- Homework -----------------------
def add_homework(user_id, subject_id, title, description, due_date, priority):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO homework (user_id, subject_id, title, description, due_date, priority) VALUES (?,?,?,?,?,?)",
        (user_id, subject_id, title, description, due_date, priority),
    )
    conn.commit()
    hid = cur.lastrowid
    conn.close()
    return hid


def get_homework(user_id):
    conn = get_connection()
    rows = conn.execute(
        """SELECT h.*, s.name as subject_name, s.color as subject_color, s.icon as subject_icon
           FROM homework h LEFT JOIN subjects s ON h.subject_id = s.id
           WHERE h.user_id = ? ORDER BY h.status ASC, h.due_date ASC""",
        (user_id,),
    ).fetchall()
    conn.close()
    return rows


def get_homework_by_id(homework_id, user_id):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM homework WHERE id = ? AND user_id = ?", (homework_id, user_id)
    ).fetchone()
    conn.close()
    return row


def update_homework(homework_id, user_id, subject_id, title, description, due_date, priority, status):
    conn = get_connection()
    conn.execute(
        """UPDATE homework SET subject_id=?, title=?, description=?, due_date=?, priority=?, status=?
           WHERE id=? AND user_id=?""",
        (subject_id, title, description, due_date, priority, status, homework_id, user_id),
    )
    conn.commit()
    conn.close()


def set_homework_status(homework_id, user_id, status):
    conn = get_connection()
    conn.execute(
        "UPDATE homework SET status=? WHERE id=? AND user_id=?", (status, homework_id, user_id)
    )
    conn.commit()
    conn.close()


def delete_homework(homework_id, user_id):
    conn = get_connection()
    conn.execute("DELETE FROM homework WHERE id = ? AND user_id = ?", (homework_id, user_id))
    conn.commit()
    conn.close()


# ----------------------- Study sessions -----------------------
def log_study_session(user_id, subject_id, date, duration_minutes, notes=""):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO study_sessions (user_id, subject_id, date, duration_minutes, notes) VALUES (?,?,?,?,?)",
        (user_id, subject_id, date, duration_minutes, notes),
    )
    conn.commit()
    sid = cur.lastrowid
    conn.close()
    return sid


def get_sessions(user_id, limit=100):
    conn = get_connection()
    rows = conn.execute(
        """SELECT s.*, sub.name as subject_name, sub.color as subject_color, sub.icon as subject_icon
           FROM study_sessions s LEFT JOIN subjects sub ON s.subject_id = sub.id
           WHERE s.user_id = ? ORDER BY s.date DESC LIMIT ?""",
        (user_id, limit),
    ).fetchall()
    conn.close()
    return rows


def get_total_minutes(user_id):
    conn = get_connection()
    row = conn.execute(
        "SELECT COALESCE(SUM(duration_minutes),0) as total FROM study_sessions WHERE user_id=?",
        (user_id,),
    ).fetchone()
    conn.close()
    return row["total"] if row else 0


def get_minutes_by_subject(user_id):
    conn = get_connection()
    rows = conn.execute(
        """SELECT COALESCE(sub.name,'Other') as name, COALESCE(sub.color,'#94a3b8') as color,
                  SUM(s.duration_minutes) as minutes
           FROM study_sessions s LEFT JOIN subjects sub ON s.subject_id = sub.id
           WHERE s.user_id=? GROUP BY sub.name ORDER BY minutes DESC""",
        (user_id,),
    ).fetchall()
    conn.close()
    return rows


def get_minutes_by_date(user_id, days=14):
    conn = get_connection()
    rows = conn.execute(
        """SELECT date, SUM(duration_minutes) as minutes
           FROM study_sessions WHERE user_id=?
           GROUP BY date ORDER BY date ASC""",
        (user_id,),
    ).fetchall()
    conn.close()
    return rows


def delete_session(session_id, user_id):
    conn = get_connection()
    conn.execute("DELETE FROM study_sessions WHERE id=? AND user_id=?", (session_id, user_id))
    conn.commit()
    conn.close()


# ----------------------- Exams -----------------------
def add_exam(user_id, subject_id, title, exam_date, description=""):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO exams (user_id, subject_id, title, exam_date, description) VALUES (?,?,?,?,?)",
        (user_id, subject_id, title, exam_date, description),
    )
    conn.commit()
    eid = cur.lastrowid
    conn.close()
    return eid


def get_exams(user_id):
    conn = get_connection()
    rows = conn.execute(
        """SELECT e.*, s.name as subject_name, s.color as subject_color, s.icon as subject_icon
           FROM exams e LEFT JOIN subjects s ON e.subject_id = s.id
           WHERE e.user_id = ? ORDER BY e.exam_date ASC""",
        (user_id,),
    ).fetchall()
    conn.close()
    return rows


def get_exam(exam_id, user_id):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM exams WHERE id=? AND user_id=?", (exam_id, user_id)
    ).fetchone()
    conn.close()
    return row


def update_exam(exam_id, user_id, subject_id, title, exam_date, description):
    conn = get_connection()
    conn.execute(
        "UPDATE exams SET subject_id=?, title=?, exam_date=?, description=? WHERE id=? AND user_id=?",
        (subject_id, title, exam_date, description, exam_id, user_id),
    )
    conn.commit()
    conn.close()


def delete_exam(exam_id, user_id):
    conn = get_connection()
    conn.execute("DELETE FROM exams WHERE id=? AND user_id=?", (exam_id, user_id))
    conn.commit()
    conn.close()


# ----------------------- Plans -----------------------
def save_plan(user_id, plan_json):
    conn = get_connection()
    conn.execute("INSERT INTO study_plans (user_id, plan_json) VALUES (?,?)", (user_id, plan_json))
    conn.commit()
    conn.close()
