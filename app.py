from flask import Flask, render_template, request, jsonify, session, redirect, url_for, Response
from datetime import datetime, timedelta
import logging
import config
from services.auth import (
    login_required, verify_pin, is_locked_out,
    record_failed_attempt, clear_failed_attempts
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(config.DATA_DIR / "app.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.permanent_session_lifetime = timedelta(hours=24)


# ============ Auth Routes ============

@app.route("/login", methods=["GET", "POST"])
def login_page():
    if not config.AUTH_ENABLED:
        session["authenticated"] = True
        return redirect(url_for("home"))

    if session.get("authenticated"):
        return redirect(url_for("home"))

    error = None
    locked_seconds = 0

    locked, remaining = is_locked_out()
    if locked:
        return render_template("login.html", error=None, locked_seconds=remaining)

    if request.method == "POST":
        pin = request.form.get("pin", "")

        if verify_pin(pin, config.PIN_HASH):
            clear_failed_attempts()
            session.permanent = True
            session["authenticated"] = True
            return redirect(url_for("home"))
        else:
            attempts_left, now_locked = record_failed_attempt()
            if now_locked:
                error = "Too many attempts. Locked for 5 minutes."
                locked_seconds = 300
            else:
                error = f"Wrong PIN. {attempts_left} attempts remaining."

    return render_template("login.html", error=error, locked_seconds=locked_seconds)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login_page"))


# ============ Protected Pages ============

@app.route("/")
@login_required
def home():
    return render_template("home.html")


@app.route("/clients")
@login_required
def clients_page():
    return render_template("clients.html")


@app.route("/export")
@login_required
def export_page():
    return render_template("export.html")


# ============ Client API ============

@app.route("/api/clients", methods=["GET"])
@login_required
def api_get_clients():
    from services.clients import get_clients
    clients = get_clients()
    return jsonify(clients)


@app.route("/api/clients", methods=["POST"])
@login_required
def api_create_client():
    from services.clients import create_client
    from services.validators import validate_client_name
    data = request.get_json()
    name = data.get("name", "").strip()

    error = validate_client_name(name)
    if error:
        return jsonify({"error": error}), 400

    result = create_client(name)
    if "error" in result:
        return jsonify(result), 400
    return jsonify(result), 201


@app.route("/api/clients/<slug>/projects", methods=["POST"])
@login_required
def api_add_project(slug):
    from services.clients import add_project
    from services.validators import validate_project_name
    data = request.get_json()
    name = data.get("name", "").strip()

    error = validate_project_name(name)
    if error:
        return jsonify({"error": error}), 400

    result = add_project(slug, name)
    if "error" in result:
        return jsonify(result), 400
    return jsonify(result), 201


@app.route("/api/clients/<slug>", methods=["DELETE"])
@login_required
def api_deactivate_client(slug):
    from services.clients import deactivate_client
    result = deactivate_client(slug)
    if "error" in result:
        return jsonify(result), 404
    return jsonify(result)


# ============ Timer API ============

@app.route("/api/timer/start", methods=["POST"])
@login_required
def api_timer_start():
    from services.timer import start_timer
    from services.validators import validate_timer_start
    data = request.get_json()

    error = validate_timer_start(data)
    if error:
        return jsonify({"error": error}), 400

    result = start_timer(data)
    if "error" in result:
        return jsonify(result), 400
    return jsonify(result)


@app.route("/api/timer/stop", methods=["POST"])
@login_required
def api_timer_stop():
    from services.timer import stop_timer
    from services.validators import validate_timer_stop
    data = request.get_json()

    error = validate_timer_stop(data)
    if error:
        return jsonify({"error": error}), 400

    result = stop_timer(data)
    if "error" in result:
        return jsonify(result), 400
    return jsonify(result)


@app.route("/api/timer/manual", methods=["POST"])
@login_required
def api_timer_manual():
    from services.timer import manual_entry
    from services.validators import validate_manual_entry
    data = request.get_json()

    error = validate_manual_entry(data)
    if error:
        return jsonify({"error": error}), 400

    result = manual_entry(data)
    if "error" in result:
        return jsonify(result), 400
    return jsonify(result), 201


# ============ Entries API ============

@app.route("/api/entries/recent", methods=["GET"])
@login_required
def api_recent_entries():
    from services.timer import get_recent_entries
    entries = get_recent_entries(limit=10)
    return jsonify(entries)


@app.route("/api/entries/<entry_id>", methods=["DELETE"])
@login_required
def api_delete_entry(entry_id):
    from services.timer import delete_entry
    result = delete_entry(entry_id)
    if "error" in result:
        return jsonify(result), 404
    return jsonify(result)


@app.route("/api/entries", methods=["GET"])
@login_required
def api_list_entries():
    from services.export import get_filtered_entries
    entries = get_filtered_entries(request.args)
    return jsonify(entries)


# ============ Export API ============

@app.route("/api/export", methods=["GET"])
@login_required
def api_export():
    from services.export import generate_export_csv
    csv_content, filename = generate_export_csv(request.args)
    return Response(
        csv_content,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


# ============ Run ============

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
