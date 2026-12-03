"""Coursework Tracker — Flask application entry point."""
import os
from datetime import date, timedelta

from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_session import Session

from helpers import login_required
from database import get_db, init_db

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
    SESSION_TYPE="filesystem",
    SESSION_PERMANENT=False,
    SESSION_USE_SIGNER=True,
    SESSION_FILE_DIR=os.environ.get("SESSION_FILE_DIR", ".flask_session"),
    DATABASE=os.environ.get("DATABASE", "tracker.db"),
)
Session(app)

CATEGORIES = ("CS50", "EE", "Personal Project", "Other")
PRIORITIES = ("Low", "Medium", "High")
STATUSES = ("Pending", "Done")


@app.teardown_appcontext
def close_db(_error=None):
    db = getattr(__import__("flask").g, "_database", None)
    if db is not None:
        db.close()


with app.app_context():
    init_db()


def task_form_values(form):
    title = form.get("title", "").strip()
    category = form.get("category", "").strip()
    due_date = form.get("due_date", "").strip()
    priority = form.get("priority", "").strip()
    notes = form.get("notes", "").strip()
    errors = []
    if not title or len(title) > 120:
        errors.append("Title is required and must be 120 characters or fewer.")
    if category not in CATEGORIES:
        errors.append("Choose a valid category.")
    try:
        date.fromisoformat(due_date)
    except ValueError:
        errors.append("Enter a valid due date.")
    if priority not in PRIORITIES:
        errors.append("Choose a valid priority.")
    if len(notes) > 2000:
        errors.append("Notes must be 2,000 characters or fewer.")
    return {"title": title, "category": category, "due_date": due_date,
            "priority": priority, "notes": notes}, errors


@app.route("/")
@login_required
def index():
    db = get_db()
    tasks = db.execute("""SELECT * FROM tasks WHERE user_id = ?
        ORDER BY due_date, id""",
        (session["user_id"],)).fetchall()
    counts = db.execute("""SELECT
        SUM(CASE WHEN status='Pending' THEN 1 ELSE 0 END) pending,
        SUM(CASE WHEN status='Done' THEN 1 ELSE 0 END) completed,
        SUM(CASE WHEN status='Pending' AND due_date BETWEEN date('now') AND date('now','+3 day') THEN 1 ELSE 0 END) due_soon
        FROM tasks WHERE user_id=?""", (session["user_id"],)).fetchone()
    today = date.today()
    soon_ids = {task["id"] for task in tasks if task["status"] == "Pending"
                and today <= date.fromisoformat(task["due_date"]) <= today + timedelta(days=3)}
    return render_template("dashboard.html", tasks=tasks, counts=counts,
                           soon_ids=soon_ids)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirmation = request.form.get("confirmation", "")
        errors = []
        if not username or len(username) > 40:
            errors.append("Username is required and must be 40 characters or fewer.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters.")
        if password != confirmation:
            errors.append("Passwords do not match.")
        db = get_db()
        if username and db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone():
            errors.append("That username is already taken.")
        if errors:
            for error in errors: flash(error, "danger")
            return render_template("register.html", username=username)
        from werkzeug.security import generate_password_hash
        db.execute("INSERT INTO users (username, hash) VALUES (?, ?)",
                   (username, generate_password_hash(password)))
        db.commit()
        flash("Account created. You can sign in now.", "success")
        return redirect(url_for("login"))
    return render_template("register.html", username="")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        from werkzeug.security import check_password_hash
        user = get_db().execute("SELECT * FROM users WHERE username=?",
                                (request.form.get("username", "").strip(),)).fetchone()
        if not user or not check_password_hash(user["hash"], request.form.get("password", "")):
            flash("Invalid username or password.", "danger")
            return render_template("login.html", username=request.form.get("username", ""))
        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        return redirect(url_for("index"))
    return render_template("login.html", username="")


@app.post("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/tasks/new", methods=["GET", "POST"])
@login_required
def create_task():
    values = {"title": "", "category": "CS50", "due_date": "", "priority": "Medium", "notes": "", "status": "Pending"}
    if request.method == "POST":
        values, errors = task_form_values(request.form)
        if errors:
            for error in errors: flash(error, "danger")
            return render_template("task_form.html", task=values, categories=CATEGORIES, priorities=PRIORITIES, heading="Add a task")
        db = get_db()
        db.execute("INSERT INTO tasks (user_id,title,category,due_date,priority,notes,status) VALUES (?,?,?,?,?,?, 'Pending')",
                   (session["user_id"], values["title"], values["category"], values["due_date"], values["priority"], values["notes"]))
        db.commit()
        flash("Task added.", "success")
        return redirect(url_for("index"))
    return render_template("task_form.html", task=values, categories=CATEGORIES, priorities=PRIORITIES, heading="Add a task")


def owned_task(task_id):
    return get_db().execute("SELECT * FROM tasks WHERE id=? AND user_id=?",
                            (task_id, session["user_id"])).fetchone()


@app.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit_task(task_id):
    task = owned_task(task_id)
    if task is None: return ("Task not found", 404)
    if request.method == "POST":
        values, errors = task_form_values(request.form)
        if errors:
            for error in errors: flash(error, "danger")
            return render_template("task_form.html", task={**values, "status": task["status"]}, categories=CATEGORIES, priorities=PRIORITIES, heading="Edit task")
        db = get_db()
        db.execute("UPDATE tasks SET title=?,category=?,due_date=?,priority=?,notes=? WHERE id=? AND user_id=?",
                   (values["title"], values["category"], values["due_date"], values["priority"], values["notes"], task_id, session["user_id"]))
        db.commit()
        flash("Task updated.", "success")
        return redirect(url_for("index"))
    return render_template("task_form.html", task=task, categories=CATEGORIES, priorities=PRIORITIES, heading="Edit task")


@app.post("/tasks/<int:task_id>/status")
@login_required
def toggle_status(task_id):
    task = owned_task(task_id)
    if task is None: return ("Task not found", 404)
    status = "Done" if task["status"] == "Pending" else "Pending"
    db = get_db()
    db.execute("UPDATE tasks SET status=?, completed_at=? WHERE id=? AND user_id=?",
               (status, date.today().isoformat() if status == "Done" else None, task_id, session["user_id"]))
    db.commit()
    flash(f"Task marked {status.lower()}.", "success")
    return redirect(request.referrer or url_for("index"))


@app.post("/tasks/<int:task_id>/delete")
@login_required
def delete_task(task_id):
    db = get_db()
    cursor = db.execute("DELETE FROM tasks WHERE id=? AND user_id=?", (task_id, session["user_id"]))
    db.commit()
    if cursor.rowcount: flash("Task deleted.", "success")
    else: return ("Task not found", 404)
    return redirect(request.referrer or url_for("index"))


@app.route("/tasks")
@login_required
def task_list():
    category = request.args.get("category", "")
    status = request.args.get("status", "")
    if category not in ("", *CATEGORIES): category = ""
    if status not in ("", *STATUSES): status = ""
    sql = "SELECT * FROM tasks WHERE user_id=?"
    params = [session["user_id"]]
    if category: sql += " AND category=?"; params.append(category)
    if status: sql += " AND status=?"; params.append(status)
    sql += " ORDER BY due_date, id"
    tasks = get_db().execute(sql, params).fetchall()
    return render_template("tasks.html", tasks=tasks, categories=CATEGORIES, statuses=STATUSES, selected_category=category, selected_status=status)


@app.route("/statistics")
@login_required
def statistics():
    db = get_db()
    weekly = db.execute("""SELECT strftime('%Y-W%W', completed_at) week, COUNT(*) count
        FROM tasks WHERE user_id=? AND status='Done' AND completed_at IS NOT NULL
        GROUP BY week ORDER BY week DESC LIMIT 8""", (session["user_id"],)).fetchall()
    categories = db.execute("""SELECT category, COUNT(*) total,
        SUM(CASE WHEN status='Done' THEN 1 ELSE 0 END) completed
        FROM tasks WHERE user_id=? GROUP BY category ORDER BY total DESC, category""", (session["user_id"],)).fetchall()
    return render_template("statistics.html", weekly=list(reversed(weekly)), categories=categories)


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
