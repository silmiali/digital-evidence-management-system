
import os
import uuid

from flask import (
    Flask, request, redirect, url_for,
    flash, render_template_string
)
from werkzeug.utils import secure_filename

from database import (
    init_database,
    add_evidence,
    get_all_evidence,
    get_evidence,
    add_custody_event,
    get_custody_events
)

from forensic_utils import (
    calculate_sha256,
    verify_file_integrity
)

app = Flask(__name__)
app.secret_key = os.environ.get(
    "SECRET_KEY", "local-development-key"
)

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

UPLOAD_FOLDER = "evidence_storage"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route("/")
def home():
    records = get_all_evidence()

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Digital Evidence Management</title>
        <style>
            body {
                font-family: Arial, sans-serif;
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
            .message {
                color: green;
                font-weight: bold;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Digital Evidence Management System</h1>
            <p>Evidence handling and SHA-256 integrity tracking</p>

            {% with messages = get_flashed_messages() %}
                {% for message in messages %}
                    <p class="message">{{ message }}</p>
                {% endfor %}
            {% endwith %}

            <h2>Register New Evidence</h2>

            <form action="/upload" method="POST"
                  enctype="multipart/form-data">

                <input name="case_id"
                       placeholder="Case ID" required>

                <input name="investigator"
                       placeholder="Investigator Name" required>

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
                    <th>Actions</th>
                </tr>

                {% for item in records %}
                <tr>
                    <td>{{ item.id }}</td>
                    <td>{{ item.case_id }}</td>
                    <td>{{ item.filename }}</td>
                    <td>{{ item.sha256[:16] }}...</td>
                    <td>
                        <a href="/verify/{{ item.id }}">Verify</a>
                        |
                        <a href="/custody/{{ item.id }}">Custody Log</a>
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

    try:
        file_hash = calculate_sha256(file_path)

        evidence_id = add_evidence(
            case_id,
            investigator,
            original_name,
            stored_name,
            file_hash
        )

        add_custody_event(
            evidence_id,
            "Evidence Uploaded",
            investigator,
            "Evidence registered and SHA-256 hash generated."
        )

        flash("Evidence registered successfully.")

    except Exception:
        if os.path.exists(file_path):
            os.remove(file_path)

        app.logger.exception("Evidence registration failed")
        flash("Evidence registration failed.")

    return redirect(url_for("home"))


@app.route("/verify/<int:evidence_id>")
def verify(evidence_id):
    item = get_evidence(evidence_id)

    if item is None:
        return "Evidence record not found.", 404

    file_path = os.path.join(
        UPLOAD_FOLDER, item["stored_name"]
    )

    if not os.path.isfile(file_path):
        return "Evidence file is missing.", 404

    is_verified = verify_file_integrity(
        file_path, item["sha256"]
    )

    status = (
        "INTEGRITY VERIFIED"
        if is_verified
        else "INTEGRITY MISMATCH"
    )

    return render_template_string("""
        <h1>Evidence Integrity Report</h1>
        <p>Filename: {{ item.filename }}</p>
        <p>Original SHA-256: {{ item.sha256 }}</p>
        <h2>{{ status }}</h2>
        <a href="/">Back to Dashboard</a>
    """, item=item, status=status)


@app.route("/custody/<int:evidence_id>")
def custody(evidence_id):
    item = get_evidence(evidence_id)

    if item is None:
        return "Evidence record not found.", 404

    events = get_custody_events(evidence_id)

    return render_template_string("""
        <h1>Chain of Custody</h1>
        <p>Evidence: {{ item.filename }}</p>

        <table border="1" cellpadding="10">
            <tr>
                <th>Action</th>
                <th>Investigator</th>
                <th>Event Time</th>
                <th>Notes</th>
            </tr>

            {% for event in events %}
            <tr>
                <td>{{ event.action }}</td>
                <td>{{ event.investigator }}</td>
                <td>{{ event.event_time }}</td>
                <td>{{ event.notes }}</td>
            </tr>
            {% endfor %}
        </table>

        <a href="/">Back to Dashboard</a>
    """, item=item, events=events)


@app.errorhandler(413)
def file_too_large(error):
    return "File too large. Maximum size is 10 MB.", 413


if __name__ == "__main__":
    init_database()
    app.run(debug=False)
