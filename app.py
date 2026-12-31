
import os
import sqlite3
import hashlib
import uuid
from datetime import datetime, timezone
from flask import Flask, request, render_template_string, redirect, url_for, flash
from werkzeug.utils import secure_filename

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY", "change-this-local-dev-key")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

UPLOAD_FOLDER = "evidence_storage"
DATABASE = "evidence.db"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def calculate_hash(file_path):
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(4096), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def init_database():
    with sqlite3.connect(DATABASE) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS evidence (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id TEXT NOT NULL,
                investigator TEXT NOT NULL,
                filename TEXT NOT NULL,
                stored_name TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                uploaded_at TEXT NOT NULL
            )
        """)


@app.route("/")
def home():
    with sqlite3.connect(DATABASE) as conn:
        conn.row_factory = sqlite3.Row
        records = conn.execute(
            "SELECT * FROM evidence ORDER BY id DESC"
        ).fetchall()

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Digital Evidence Management</title>
        <style>
            body {
                font-family: Arial;
                background: #f2f4f8;
                margin: 40px;
            }
            .container {
                background: white;
                padding: 25px;
                border-radius: 12px;
            }
            input, button {
                padding: 10px;
                margin: 7px;
            }
            table {
                width: 100%;
                margin-top: 25px;
                border-collapse: collapse;
            }
            td, th {
                padding: 12px;
                border-bottom: 1px solid #ddd;
                text-align: left;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Digital Evidence Management System</h1>
            <p>Evidence acquisition and SHA-256 integrity tracking</p>

            <h2>Register New Evidence</h2>
            <form action="/upload" method="POST"
                  enctype="multipart/form-data">
                <input name="case_id" placeholder="Case ID" required>
                <input name="investigator" placeholder="Investigator Name" required>
                <br>
                <input type="file" name="evidence" required>
                <button type="submit">Upload Evidence</button>
            </form>

            <h2>Evidence Records</h2>
            <table>
                <tr>
                    <th>ID</th>
                    <th>Case ID</th>
                    <th>Filename</th>
                    <th>SHA-256</th>
                    <th>Action</th>
                </tr>
                {% for item in records %}
                <tr>
                    <td>{{ item.id }}</td>
                    <td>{{ item.case_id }}</td>
                    <td>{{ item.filename }}</td>
                    <td>{{ item.sha256[:16] }}...</td>
                    <td>
                        <a href="/verify/{{ item.id }}">Verify</a>
                    </td>
                </tr>
                {% endfor %}
            </table>
        </div>
    </body>
    </html>
    """, records=records)


@app.route("/upload", methods=["POST"])
def upload():
    case_id = request.form.get("case_id", "").strip()
    investigator = request.form.get("investigator", "").strip()
    uploaded_file = request.files.get("evidence")

    if not case_id or not investigator or not uploaded_file:
        flash("All fields are required.")
        return redirect(url_for("home"))

    if not uploaded_file.filename:
        flash("Please select a file.")
        return redirect(url_for("home"))

    original_name = secure_filename(uploaded_file.filename)

    if not original_name:
        flash("Invalid filename.")
        return redirect(url_for("home"))

    stored_name = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_FOLDER, stored_name)

    uploaded_file.save(file_path)
    file_hash = calculate_hash(file_path)

    timestamp = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DATABASE) as conn:
        conn.execute("""
            INSERT INTO evidence
            (case_id, investigator, filename, stored_name,
             sha256, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            case_id, investigator, original_name,
            stored_name, file_hash, timestamp
        ))

    flash("Evidence registered successfully.")
    return redirect(url_for("home"))


@app.route("/verify/<int:evidence_id>")
def verify(evidence_id):
    with sqlite3.connect(DATABASE) as conn:
        conn.row_factory = sqlite3.Row
        item = conn.execute(
            "SELECT * FROM evidence WHERE id = ?",
            (evidence_id,)
        ).fetchone()

    if item is None:
        return "Evidence record not found.", 404

    file_path = os.path.join(UPLOAD_FOLDER, item["stored_name"])

    if not os.path.isfile(file_path):
        return "Evidence file is missing.", 404

    current_hash = calculate_hash(file_path)
    status = "INTEGRITY VERIFIED" if current_hash == item["sha256"] else "INTEGRITY MISMATCH"

    return f"""
        <h1>Evidence Integrity Report</h1>
        <p>File: {item['filename']}</p>
        <p>Original SHA-256: {item['sha256']}</p>
        <p>Current SHA-256: {current_hash}</p>
        <h2>{status}</h2>
        <a href="/">Back to Dashboard</a>
    """


@app.errorhandler(413)
def file_too_large(error):
    return "File too large. Maximum size is 10 MB.", 413


if __name__ == "__main__":
    init_database()
    app.run(debug=True)
