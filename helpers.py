"""Shared authentication helpers, following the CS50 Finance pattern."""
from functools import wraps
from flask import redirect, session, url_for


def login_required(function):
    @wraps(function)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return decorated_function
