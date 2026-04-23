import sqlite3
from datetime import datetime
import jdatetime

DB_NAME = "tasks.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("DROP TABLE IF EXISTS tasks")
        conn.execute("""
            CREATE TABLE tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                task TEXT NOT NULL,
                done BOOLEAN NOT NULL DEFAULT 0,
                created_date TEXT,
                deadline TEXT
            )
        """)

def get_current_date():
    """برگردوندن تاریخ امروز به شمسی"""
    today = jdatetime.date.today()
    return today.strftime("%Y/%m/%d")

def convert_to_jalali(date_str):
    """تبدیل تاریخ میلادی به شمسی (برای مواقع ضروری)"""
    try:
        # اگر تاریخ به فرمت میلادی بود
        if '-' in date_str:
            gregorian = datetime.strptime(date_str, "%Y-%m-%d")
            jalali = jdatetime.date.fromgregorian(date=gregorian)
            return jalali.strftime("%Y/%m/%d")
    except:
        pass
    return date_str

def convert_to_gregorian(date_str):
    """تبدیل تاریخ شمسی به میلادی برای ذخیره"""
    try:
        if '/' in date_str:
            parts = date_str.split('/')
            if len(parts) == 3:
                year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
                jalali = jdatetime.date(year, month, day)
                gregorian = jalali.togregorian()
                return gregorian.strftime("%Y-%m-%d")
    except:
        pass
    return date_str

def add_task(user_id, task_text, deadline=None):
    with get_db() as conn:
        created_date = get_current_date()
        conn.execute(
            "INSERT INTO tasks (user_id, task, created_date, deadline) VALUES (?, ?, ?, ?)",
            (user_id, task_text, created_date, deadline)
        )

def get_tasks(user_id, only_done=None):
    with get_db() as conn:
        if only_done is True:
            cur = conn.execute(
                "SELECT id, task, done, created_date, deadline FROM tasks WHERE user_id=? AND done=1 ORDER BY id DESC",
                (user_id,)
            )
        elif only_done is False:
            cur = conn.execute(
                "SELECT id, task, done, created_date, deadline FROM tasks WHERE user_id=? AND done=0 ORDER BY id DESC",
                (user_id,)
            )
        else:
            cur = conn.execute(
                "SELECT id, task, done, created_date, deadline FROM tasks WHERE user_id=? ORDER BY id DESC",
                (user_id,)
            )
        return cur.fetchall()

def get_task_by_id(task_id, user_id):
    with get_db() as conn:
        cur = conn.execute(
            "SELECT id, task, done, created_date, deadline FROM tasks WHERE id=? AND user_id=?",
            (task_id, user_id)
        )
        return cur.fetchone()

def mark_done(task_id, user_id):
    with get_db() as conn:
        conn.execute(
            "UPDATE tasks SET done=1 WHERE id=? AND user_id=?",
            (task_id, user_id)
        )

def delete_task(task_id, user_id):
    with get_db() as conn:
        conn.execute(
            "DELETE FROM tasks WHERE id=? AND user_id=?",
            (task_id, user_id)
        )

def update_task_text(task_id, user_id, new_text):
    with get_db() as conn:
        conn.execute(
            "UPDATE tasks SET task=? WHERE id=? AND user_id=?",
            (new_text, task_id, user_id)
        )

def update_deadline(task_id, user_id, deadline):
    """ذخیره ددلاین شمسی"""
    with get_db() as conn:
        conn.execute(
            "UPDATE tasks SET deadline=? WHERE id=? AND user_id=?",
            (deadline, task_id, user_id)
        )

def get_stats(user_id):
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM tasks WHERE user_id=?", (user_id,)).fetchone()[0]
        done = conn.execute("SELECT COUNT(*) FROM tasks WHERE user_id=? AND done=1", (user_id,)).fetchone()[0]
        pending = total - done
        return {"total": total, "done": done, "pending": pending}

def get_tasks_by_date(user_id, date):
    """گرفتن کارهای یک تاریخ خاص"""
    with get_db() as conn:
        cur = conn.execute(
            "SELECT id, task, done, created_date, deadline FROM tasks WHERE user_id=? AND created_date=? ORDER BY id DESC",
            (user_id, date)
        )
        return cur.fetchall()