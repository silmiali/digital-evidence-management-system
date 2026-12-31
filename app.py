
import os
import uuid

from flask import (
    Flask, request, redirect, url_for,
    flash, render_template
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
app.secret_key = os.environ.get("SECRET_KEY", "local-development-key")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

UPLOAD_FOLDER = "evidence_storage"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route("/")
def home():
    records = get_all_evidence()
    return render_template("index.html", records=records)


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

    file_path = os.path.join(UPLOAD_FOLDER, item["stored_name"])

    if not os.path.isfile(file_path):
        return "Evidence file is missing.", 404

    is_verified = verify_file_integrity(file_path, item["sha256"])

    status = (
        "INTEGRITY VERIFIED"
        if is_verified
        else "INTEGRITY MISMATCH"
    )

    return render_template(
        "evidence.html",
        item=item,
        status=status
    )


@app.route("/custody/<int:evidence_id>")
def custody(evidence_id):
    item = get_evidence(evidence_id)

    if item is None:
        return "Evidence record not found.", 404

    events = get_custody_events(evidence_id)

    return render_template(
        "custody.html",
        item=item,
        events=events
    )


@app.errorhandler(413)
def file_too_large(error):
    return "File too large. Maximum size is 10 MB.", 413


if __name__ == "__main__":
    init_database()
    app.run(debug=False)

