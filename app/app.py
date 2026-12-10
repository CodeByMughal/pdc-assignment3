"""
Simple Notes web application (Flask + MySQL).

- GET  /        -> shows a form and the list of notes stored in MySQL
- POST /add     -> saves a new note into MySQL, then redirects to /
- GET  /health  -> returns 200 OK when the app can talk to the database

Database settings come from environment variables so the same image
works anywhere (inside Docker the DB host is the container name "mysql-db").
"""
import os
import time

import mysql.connector
from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", "rootpass"),
    "database": os.environ.get("DB_NAME", "notesdb"),
}


def get_connection():
    """Open a new connection to the MySQL database."""
    return mysql.connector.connect(**DB_CONFIG)


def init_db(retries=30, delay=3):
    """Wait for MySQL to be ready, then create the notes table.

    MySQL needs 15-30 seconds to start inside a container, so we retry
    instead of crashing on the first failed connection.
    """
    for attempt in range(1, retries + 1):
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(
                "CREATE TABLE IF NOT EXISTS notes ("
                "id INT AUTO_INCREMENT PRIMARY KEY, "
                "content VARCHAR(255) NOT NULL)"
            )
            conn.commit()
            cur.close()
            conn.close()
            print("Database is ready.")
            return
        except mysql.connector.Error as err:
            print(f"DB not ready (attempt {attempt}/{retries}): {err}")
            time.sleep(delay)
    raise RuntimeError("Could not connect to the database.")


@app.route("/")
def index():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, content FROM notes ORDER BY id DESC")
    notes = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("index.html", notes=notes)


@app.route("/add", methods=["POST"])
def add_note():
    content = request.form.get("content", "").strip()
    if content:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO notes (content) VALUES (%s)", (content,))
        conn.commit()
        cur.close()
        conn.close()
    return redirect(url_for("index"))


@app.route("/health")
def health():
    try:
        conn = get_connection()
        conn.close()
        return {"status": "ok"}, 200
    except mysql.connector.Error:
        return {"status": "db-unavailable"}, 503


if __name__ == "__main__":
    init_db()
    # 0.0.0.0 = listen on all interfaces, so it is reachable from outside the container
    app.run(host="0.0.0.0", port=5000)
