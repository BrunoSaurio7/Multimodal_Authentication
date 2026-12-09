import hmac
import re
import secrets
import time
from pathlib import Path
from flask import Flask, abort, flash, redirect, render_template, request
from flask import session, url_for
from authentication import authenticate_multimodal, log_event
from biometrics import ENROLMENT_SAMPLES, enrol_face, load_model, verify_face
from database import get_user, init_db, register_user, update_password
from password import change_password, hash_password, is_strong_password, verify_password
from preprocessing import PHOTO_EXTENSIONS
from secret_sharing import verify_shared_secret

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

FACE_TIMEOUT = 300

model = load_model()
init_db()

def image_stream(uploaded):
    if uploaded is None or not uploaded.filename:
        raise ValueError("Please select an image")

    if Path(uploaded.filename).suffix.lower() not in PHOTO_EXTENSIONS:
        raise ValueError("Only JPG, JPEG and PNG images are supported")

    return uploaded.stream

def credential_token(user):
    return hmac.new(
        app.secret_key.encode(), user["password_hash"].encode(), "sha256"
    ).hexdigest()

def valid_session(user):
    if user is None or user["model_id"] != model["model_id"]:
        return False

    return hmac.compare_digest(
        session.get("credential_token", ""), credential_token(user)
    )

@app.context_processor
def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return {"csrf_token": session["csrf_token"]}

@app.before_request
def check_csrf():
    if request.method == "POST":
        token = request.form.get("csrf_token", "")
        expected = session.get("csrf_token", "")
        if not expected or not hmac.compare_digest(token.encode(), expected.encode()):
            abort(400)

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        session.clear()
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        user = get_user(username)

        password_valid = (
            user is not None
            and len(password) <= 128
            and verify_password(password, user["password_hash"])
        )
        log_event(username, "PASSWORD", password_valid)

        if password_valid:
            if user["model_id"] != model["model_id"]:
                log_event(username, "LOGIN", False)
                flash("Biometric enrolment must be updated.")
                return redirect(url_for("login"))

            session["pending_user"] = username
            session["pending_time"] = time.time()
            session["credential_token"] = credential_token(user)
            return redirect(url_for("verification"))

        log_event(username, "LOGIN", False)
        flash("Incorrect username or password.")
    else:
        session.pop("pending_user", None)
        session.pop("pending_time", None)

    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        confirmation = request.form.get("confirmation", "")
        photos = request.files.getlist("faces")

        if not re.fullmatch(r"[A-Za-z0-9_]{3,32}", username):
            flash("Invalid username.")
        elif username in model["identities"]:
            flash("This username is reserved.")
        elif get_user(username) is not None:
            flash("Username already exists.")
        elif len(password) > 128 or not is_strong_password(password):
            flash("Password does not meet the security policy.")
        elif password != confirmation:
            flash("Passwords do not match.")
        elif len(photos) != ENROLMENT_SAMPLES:
            flash(f"Please upload exactly {ENROLMENT_SAMPLES} face images.")
        else:
            try:
                images = [image_stream(photo) for photo in photos]
                template = enrol_face(images, model)
                registered = register_user(
                    username, hash_password(password), template, model["model_id"]
                )
                if registered:
                    log_event(username, "REGISTRATION", True)
                    flash("Account registered successfully.")
                    return redirect(url_for("login"))

                flash("Username already exists.")
            except ValueError as error:
                flash(str(error))

        log_event(username, "REGISTRATION", False)

    return render_template("register.html")

@app.route("/verification", methods=["GET", "POST"])
def verification():
    username = session.get("pending_user")
    started = session.get("pending_time", 0)

    if not username or time.time() - started > FACE_TIMEOUT:
        session.clear()
        flash("Please sign in again.")
        return redirect(url_for("login"))

    user = get_user(username)
    if not valid_session(user):
        session.clear()
        log_event(username, "LOGIN", False)
        return redirect(url_for("login"))

    if request.method == "POST":
        try:
            image = image_stream(request.files.get("face"))
            face_valid, _ = verify_face(image, user["face_template"], model)
        except ValueError as error:
            log_event(username, "FACE", False)
            log_event(username, "LOGIN", False)
            session.clear()
            flash(str(error))
            return redirect(url_for("login"))

        log_event(username, "FACE", face_valid)
        password_valid = True
        accepted = authenticate_multimodal(password_valid, face_valid)

        if accepted:
            accepted = verify_shared_secret(password_valid, face_valid)
            log_event(username, "SECRET_SHARING", accepted)
            if not accepted:
                session.clear()
                log_event(username, "LOGIN", False)
                flash("Secret reconstruction failed. Access denied.")
                return redirect(url_for("login"))

        session.clear()
        log_event(username, "LOGIN", accepted)

        if accepted:
            session["username"] = username
            session["credential_token"] = credential_token(user)
            return redirect(url_for("dashboard"))

        flash("Face verification failed. Access denied.")
        return redirect(url_for("login"))

    return render_template("verification.html")

@app.route("/dashboard")
def dashboard():
    username = session.get("username")
    if not username:
        return redirect(url_for("login"))

    if not valid_session(get_user(username)):
        session.clear()
        return redirect(url_for("login"))

    return render_template("dashboard.html", username=username)

@app.route("/change-password", methods=["GET", "POST"])
def change_password_page():
    username = session.get("username")
    if not username:
        return redirect(url_for("login"))

    user = get_user(username)
    if not valid_session(user):
        session.clear()
        return redirect(url_for("login"))

    if request.method == "POST":
        old_password = request.form.get("old_password", "")
        new_password = request.form.get("new_password", "")
        confirmation = request.form.get("confirmation", "")

        if new_password != confirmation:
            flash("Passwords do not match.")
        else:
            new_hash = change_password(old_password, new_password, user["password_hash"])
            if new_hash is None:
                flash("Incorrect password or weak new password.")
                log_event(username, "PASSWORD_CHANGE", False)
            elif update_password(username, new_hash):
                log_event(username, "PASSWORD_CHANGE", True)
                session.clear()
                flash("Password changed successfully.")
                return redirect(url_for("login"))
            else:
                flash("Password change failed.")
                log_event(username, "PASSWORD_CHANGE", False)

    return render_template("change_password.html")

@app.route("/logout", methods=["POST"])
def logout():
    username = session.get("username")
    if username:
        log_event(username, "LOGOUT", True)

    session.clear()
    return redirect(url_for("login"))

@app.errorhandler(413)
def file_too_large(error):
    session.clear()
    flash("The server could not accept this upload.")
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run()