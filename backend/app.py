
from flask import Flask, send_from_directory, request, jsonify, render_template, session, redirect, url_for
import os
import sqlite3
from functools import wraps
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "cloud_storage_demo_secret_key"

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
DATABASE = os.path.join(os.path.dirname(__file__), "users.db")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# Create database
def create_database():
    conn = sqlite3.connect(DATABASE)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# Login security
def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


# Create separate folder for each user
def get_user_folder():
    username = secure_filename(session["username"])
    user_folder = os.path.join(UPLOAD_FOLDER, username)

    os.makedirs(user_folder, exist_ok=True)

    return user_folder


# Home page
@app.route("/")
@login_required
def home():
    return send_from_directory("../frontend", "index.html")


# CSS file
@app.route("/style.css")
def get_css():
    return send_from_directory("../frontend", "style.css")


# JavaScript file
@app.route("/script.js")
def get_js():
    return send_from_directory("../frontend", "script.js")


# Registration page
@app.route("/register")
def register_page():
    return render_template("register.html")


# Register user
@app.route("/register", methods=["POST"])
def register():
    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    if not username or not email or len(password) < 8:
        return "Please enter valid details. Password must have at least 8 characters."

    hashed_password = generate_password_hash(password)

    conn = sqlite3.connect(DATABASE)

    try:
        conn.execute(
            "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
            (username, email, hashed_password)
        )

        conn.commit()
        return "Registration successful!"

    except sqlite3.IntegrityError:
        return "Username or email already exists."

    finally:
        conn.close()


# Login page and login user
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "GET":
        return render_template("login.html")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    conn = sqlite3.connect(DATABASE)

    user = conn.execute(
        "SELECT username, password FROM users WHERE username = ?",
        (username,)
    ).fetchone()

    conn.close()

    if user and check_password_hash(user[1], password):
        session["username"] = user[0]
        return redirect(url_for("home"))

    return "Invalid username or password."


# Get logged-in username
@app.route("/user")
@login_required
def get_user():
    return jsonify({
        "username": session["username"]
    })


# Get user profile
@app.route("/profile")
@login_required
def user_profile():

    username = session["username"]

    conn = sqlite3.connect(DATABASE)

    user = conn.execute(
        "SELECT username, email FROM users WHERE username = ?",
        (username,)
    ).fetchone()

    conn.close()

    if user is None:
        return "User not found", 404

    return jsonify({
        "username": user[0],
        "email": user[1]
    })


# Update user profile
@app.route("/update-profile", methods=["POST"])
@login_required
def update_profile():

    data = request.get_json(silent=True) or {}

    username = data.get("username", "").strip()
    email = data.get("email", "").strip()

    if not username or not email:
        return "Please enter username and email", 400

    old_username = session["username"]

    conn = sqlite3.connect(DATABASE)

    try:
        conn.execute(
            "UPDATE users SET username = ?, email = ? WHERE username = ?",
            (username, email, old_username)
        )

        conn.commit()

        session["username"] = username

        old_folder = os.path.join(
            UPLOAD_FOLDER, secure_filename(old_username)
        )
        new_folder = os.path.join(
            UPLOAD_FOLDER, secure_filename(username)
        )

        if old_folder != new_folder and os.path.isdir(old_folder):
            if not os.path.exists(new_folder):
                os.rename(old_folder, new_folder)

        return "Profile updated successfully!"

    except sqlite3.IntegrityError:
        return "Username or email already exists!", 400

    finally:
        conn.close()


# Change Password
@app.route("/change-password", methods=["POST"])
@login_required
def change_password():

    data = request.get_json(silent=True) or {}

    current_password = data.get("current_password", "")
    new_password = data.get("new_password", "")
    confirm_password = data.get("confirm_password", "")

    conn = sqlite3.connect(DATABASE)

    user = conn.execute(
        "SELECT password FROM users WHERE username = ?",
        (session["username"],)
    ).fetchone()

    if not user or not check_password_hash(user[0], current_password):
        conn.close()
        return "Current password is incorrect!", 400

    if len(new_password) < 8:
        conn.close()
        return "New password must have at least 8 characters!", 400

    if new_password != confirm_password:
        conn.close()
        return "New passwords do not match!", 400

    hashed_password = generate_password_hash(new_password)

    conn.execute(
        "UPDATE users SET password = ? WHERE username = ?",
        (hashed_password, session["username"])
    )

    conn.commit()
    conn.close()

    return "Password changed successfully!"


# Upload file
@app.route("/upload", methods=["POST"])
@login_required
def upload_file():

    if "file" not in request.files:
        return "No file selected"

    file = request.files["file"]

    if file.filename == "":
        return "No file selected"

    filename = secure_filename(file.filename)

    if not filename:
        return "Invalid file name"

    user_folder = get_user_folder()

    file.save(os.path.join(user_folder, filename))

    return "File uploaded successfully!"


# Display logged-in user's files
@app.route("/files")
@login_required
def get_files():

    user_folder = get_user_folder()
    files = os.listdir(user_folder)

    return jsonify(files)


# Calculate storage usage
@app.route("/storage")
@login_required
def storage_usage():

    user_folder = get_user_folder()
    files = os.listdir(user_folder)

    total_size = 0

    for file in files:
        file_path = os.path.join(user_folder, file)

        if os.path.isfile(file_path):
            total_size += os.path.getsize(file_path)

    return jsonify({
        "used_bytes": total_size,
        "used_mb": round(total_size / (1024 * 1024), 2),
        "total_mb": 100
    })


# Download logged-in user's file
@app.route("/download/<filename>")
@login_required
def download_file(filename):

    safe_name = secure_filename(filename)
    user_folder = get_user_folder()

    return send_from_directory(
        user_folder,
        safe_name,
        as_attachment=True
    )


# Delete logged-in user's file
@app.route("/delete/<filename>", methods=["POST"])
@login_required
def delete_file(filename):

    safe_name = secure_filename(filename)
    user_folder = get_user_folder()
    file_path = os.path.join(user_folder, safe_name)

    if os.path.isfile(file_path):
        os.remove(file_path)
        return "File deleted successfully!"

    return "File not found!"

# Rename uploaded file
@app.route("/rename/<filename>", methods=["POST"])
@login_required
def rename_file(filename):

    old_name = secure_filename(filename)

    data = request.get_json(silent=True) or {}
    new_name = secure_filename(data.get("new_name", ""))

    if not new_name:
        return "Please enter a valid file name", 400

    user_folder = get_user_folder()

    old_path = os.path.join(user_folder, old_name)
    new_path = os.path.join(user_folder, new_name)

    if not os.path.isfile(old_path):
        return "File not found!", 404

    if os.path.exists(new_path):
        return "File name already exists!", 400

    os.rename(old_path, new_path)

    return "File renamed successfully!"



# Logout
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# Run application
if __name__ == "__main__":
    create_database()
    app.run(debug=True)
