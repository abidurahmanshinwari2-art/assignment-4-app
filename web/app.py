import os
import time
from html import escape
from pathlib import Path

from flask import Flask, redirect, request, url_for
import mysql.connector

TITLE = "SP22-BCS-108 Notes"
REGISTRATION = "SP22-BCS-108"

app = Flask(__name__)
delay_file = Path(__file__).with_name("RESPONSE_DELAY")
if not delay_file.exists():
    delay_file = delay_file.parent.parent / "RESPONSE_DELAY"
RESPONSE_DELAY = float(delay_file.read_text().strip())
if not 0 <= RESPONSE_DELAY <= 5:
    raise ValueError("RESPONSE_DELAY must be between 0 and 5 seconds")


def connect():
    last_error = None
    for _ in range(2):
        try:
            return mysql.connector.connect(
                host=os.environ.get("DB_HOST", "db"),
                port=int(os.environ.get("DB_PORT", "3306")),
                database=os.environ.get("DB_NAME", "notes108"),
                user=os.environ.get("DB_USER", "appuser"),
                password=os.environ["DB_PASSWORD"],
                use_pure=True,
                connection_timeout=2,
            )
        except mysql.connector.Error as exc:
            last_error = exc
            time.sleep(0.1)
    raise last_error


def query(sql, params=(), fetch=True):
    connection = connect()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(sql, params)
        if fetch:
            return cursor.fetchall()
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()


def student():
    rows = query(
        "SELECT registration, full_name, title FROM student ORDER BY id LIMIT 1"
    )
    if rows:
        return rows[0]
    return {
        "registration": REGISTRATION,
        "full_name": "Abidurahman Shinwari",
        "title": TITLE,
    }


def page(body, title):
    record = student()
    registration = escape(record["registration"])
    full_name = escape(record["full_name"])
    heading = escape(record["title"])
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="stylesheet" href="/static/notes.css">
  <title>{escape(title)}</title>
</head>
<body>
  <header>
    <h1 id="app-title">{heading}</h1>
    <p id="registration">Registration Number: {registration}</p>
    <p id="student-name">Name: {full_name}</p>
    <p id="db-source">Student details and notes are read from the MySQL database.</p>
    <nav>
      <a id="nav-home" href="/">Home</a>
      <a id="nav-notes" href="/notes">Notes</a>
      <a id="nav-about" href="/about">About</a>
    </nav>
  </header>
  <main>
    {body}
  </main>
  <footer id="site-footer">SP22-BCS-108</footer>
</body>
</html>"""


@app.get("/healthz")
def health():
    return "ok"


@app.get("/readyz")
def ready():
    query("SELECT id FROM student LIMIT 1")
    return "ready"


@app.get("/")
def home():
    time.sleep(RESPONSE_DELAY)
    body = """
    <h2>Campus notebook</h2>
    <p id="home-intro">Save and search your course notes. This demo is shared, so use sample data only.</p>
    <p><a id="open-notes" href="/notes">Open the notes list</a></p>
    """
    return page(body, TITLE)


@app.get("/about")
def about():
    body = """
    <h2 id="about-heading">About this application</h2>
    <p id="about-text">This Flask application stores notes in MySQL and supports live cluster monitoring.</p>
    """
    return page(body, "About " + TITLE)


@app.get("/notes")
def notes():
    term = (request.args.get("q") or "").strip()
    message = ""
    if request.args.get("added") == "1":
        message = '<p id="flash">Note saved.</p>'
    elif request.args.get("deleted") == "1":
        message = '<p id="flash">Note deleted.</p>'
    error = ""
    if request.args.get("error") == "missing":
        error = '<p id="validation-error">Title and body are required.</p>'

    if term:
        rows = query(
            "SELECT id, title, body FROM notes WHERE title LIKE %s OR body LIKE %s ORDER BY id",
            (f"%{term}%", f"%{term}%"),
        )
    else:
        rows = query("SELECT id, title, body FROM notes ORDER BY id")

    items = []
    for row in rows:
        items.append(
            f"""<li class="note" data-note-id="{row['id']}">
              <h3 class="note-title">{escape(row['title'])}</h3>
              <p class="note-body">{escape(row['body'])}</p>
              <form method="post" action="/notes/{row['id']}/delete">
                <button type="submit" class="delete-note">Delete</button>
              </form>
            </li>"""
        )
    if items:
        listing = f'<ul id="note-list">{"".join(items)}</ul>'
        empty = ""
    else:
        listing = '<ul id="note-list"></ul>'
        empty = '<p id="empty-state">No notes match your search.</p>'

    body = f"""
    <h2 id="notes-heading">Notes</h2>
    {message}
    {error}
    <p id="note-count">Notes shown: {len(rows)}</p>
    <form id="search-form" method="get" action="/notes">
      <label for="search">Search</label>
      <input id="search" name="q" value="{escape(term)}">
      <button id="search-button" type="submit">Search</button>
    </form>
    <form id="add-note" method="post" action="/notes">
      <label for="note-title">Title</label>
      <input id="note-title" name="title">
      <label for="note-body">Body</label>
      <textarea id="note-body" name="body"></textarea>
      <button id="save-note" type="submit">Save note</button>
    </form>
    {listing}
    {empty}
    """
    return page(body, "Notes")


@app.post("/notes")
def add_note():
    title = (request.form.get("title") or "").strip()
    body = (request.form.get("body") or "").strip()
    if not title or not body:
        return redirect(url_for("notes", error="missing"))
    query(
        "INSERT INTO notes (title, body) VALUES (%s, %s)",
        (title[:120], body[:500]),
        fetch=False,
    )
    return redirect(url_for("notes", added="1"))


@app.post("/notes/<int:note_id>/delete")
def delete_note(note_id):
    query("DELETE FROM notes WHERE id = %s", (note_id,), fetch=False)
    return redirect(url_for("notes", deleted="1"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
