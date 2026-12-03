# Studyday — Coursework and Deadline Tracker

Studyday is a small web app for keeping coursework, personal projects, and other deadlines in one place. It was built for the ordinary problem of having assignments scattered across course pages, notes, and memory. A signed-in student can record a task’s title, category, due date, priority, notes, and status, then return to a dashboard that makes the next few days easier to scan. The example categories are CS50, EE, Personal Project, and Other, but the project is intentionally simple to adapt to a different course or routine.

This is a working Flask application rather than a static mock-up. It supports account creation and sign-in, adding and editing tasks, deleting with a confirmation step, and marking tasks pending or done. Each account sees only its own tasks. The dashboard summarizes pending, completed, and soon-due work, and places the task list in due-date order. The All Tasks page adds category and status filters. The Statistics page shows completions by week and how many tasks belong to each category. When there is nothing to show, the pages provide an empty-state message and a route back into the app.

## A tour of the project

`app.py` is the application’s center. It creates and configures the Flask app, enables Flask-Session, initializes the database on startup, and defines the routes used by the pages. The registration and login routes use Werkzeug’s password-hashing functions; the submitted password is checked against a stored hash, never compared with a saved plain-text password. The task routes validate form fields, use parameterized SQL statements, and include the signed-in user’s ID in task reads and changes. Keeping that ownership condition close to the data operation makes the account boundary easier to see and review. The same file contains the category and priority choices and the queries that calculate dashboard and statistics summaries.

`database.py` handles SQLite connections and creates the schema. The `users` table stores a unique username and password hash. The `tasks` table stores each task and refers to its owner through `user_id`; the relationship uses a foreign key, with checks on status and priority values. An index helps look up tasks by owner and due date. Database creation happens automatically when the app starts, so a separate setup command or committed database file is not needed. The connection is opened when a request needs it and closed when Flask finishes that request.

`helpers.py` contains the `login_required` decorator. Routes that display or change private task data use it, so visitors without a signed-in session are sent to the login page. `requirements.txt` lists the two external Python packages the app needs: Flask and Flask-Session. SQLite, date handling, and the rest of the standard library come with Python. `.gitignore` keeps the local database, session files, Python cache, virtual environment, and local environment file out of version control.

The `templates/` directory contains the Jinja pages. `base.html` supplies the shared navigation, flash-message area, page frame, footer, and Bootstrap resources. `dashboard.html` renders the summary cards and task list. `task_form.html` is used for both creating and editing a task, which keeps those forms consistent. `tasks.html` shows the filter controls and full task list. `statistics.html` draws simple weekly bars and category workload summaries from the data passed by Flask. `login.html` and `register.html` contain the account forms. Reusing the base template means a navigation or layout change can be made once and carried across all pages.

`static/style.css` contains the visual design layered over Bootstrap. The interface uses a dark navy background, lighter navy cards, readable pale text, and blue action accents. Status and priority labels use distinct colors so the meaning is still visible at a glance. Layout rules let the task rows, filters, and summary cards adapt to narrower screens. Bootstrap handles common responsive components and the navigation menu; the project-specific stylesheet gives the app its own look. The templates load Bootstrap and two fonts from CDNs, so those assets require an internet connection in the browser.

## Run it locally

You need Python 3.10 or newer and pip. From PowerShell, move into this folder, create a virtual environment, activate it, and install the requirements:

```powershell
cd "path\to\coursework_tracker"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks the activation script, allow it only for the current window and retry activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Before starting the app, set a secret key for Flask’s signed session data, then launch the server:

```powershell
$env:SECRET_KEY = "replace-this-with-a-long-random-value"
python app.py
```

Visit [http://127.0.0.1:5000](http://127.0.0.1:5000) in a browser and create an account. Keep the terminal window open while using the local app; it runs the development server. Press Ctrl+C there when you are finished. The first run creates `tracker.db` and the `.flask_session/` directory in the project folder. You can set `DATABASE` to choose another SQLite file location. Do not use the built-in debug server as a public production deployment; for a real deployment, configure a strong secret, HTTPS, and a production WSGI server.

## A few design decisions

SQLite keeps this project easy to start: there is no separate database service to install, and the schema is small enough to understand in one place. Flask and Jinja keep the request flow visible, which suits a coursework project where it is useful to follow a form from route to template and back. The account-specific SQL condition is repeated on task operations on purpose; task ownership is a security requirement, so the boundary should be explicit rather than hidden in a generic abstraction.

The task form is shared for adding and editing because both operations collect the same fields. Status changes have a dedicated action, separate from editing task details, and destructive deletion requires a confirmation dialog. The weekly chart is drawn with HTML and CSS rather than adding a charting dependency: it only needs to communicate a few counts, and keeping it lightweight makes the app easier to install. The current completion chart reports the most recent weeks with completed tasks, while category totals include both pending and completed tasks so the workload view reflects everything being tracked.

This project aims to be approachable and practical rather than a full learning-management system. It is a useful base for adding features such as recurring tasks, reminders, or export while keeping the present data model and routes understandable.
