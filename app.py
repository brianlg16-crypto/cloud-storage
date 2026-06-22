"""
Cloud Storage API — Flask
=========================
Routes:
  POST   /auth/register        Register a new user
  POST   /auth/login           Login → receive JWT
  GET    /files                List your files
  POST   /files/upload         Upload a file
  GET    /files/download/<name> Download a file
  DELETE /files/<name>         Delete a file
  GET    /health               Health check
"""

import os
import json
import hashlib
from flask import Flask, request, jsonify, send_from_directory, abort
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    jwt_required,
    get_jwt_identity,
)
from config import Config
from utils.helpers import allowed_file, user_folder, safe_filename, file_info

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.config.from_object(Config)

CORS(app)
jwt = JWTManager(app)

# Ensure base uploads folder exists
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

# ---------------------------------------------------------------------------
# Minimal user "database" — stored as a JSON file for simplicity.
# Replace with a real DB (SQLite, PostgreSQL, …) in production.
# ---------------------------------------------------------------------------
USERS_FILE = os.path.join(os.path.dirname(__file__), "users.json")


def load_users() -> dict:
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, "r") as f:
        return json.load(f)


def save_users(users: dict) -> None:
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/health")
def health():
    return jsonify({"status": "ok"}), 200

@app.get("/")
def index():
    return send_from_directory(os.path.dirname(__file__), "index.html")


# ---------------------------------------------------------------------------
# Auth routes
# ---------------------------------------------------------------------------
@app.post("/auth/register")
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400

    users = load_users()
    if username in users:
        return jsonify({"error": "Username already exists"}), 409

    users[username] = {"password_hash": hash_password(password)}
    save_users(users)

    # Create the user's private folder right away
    user_folder(username)

    return jsonify({"message": f"User '{username}' registered successfully"}), 201


@app.post("/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    users = load_users()
    user = users.get(username)

    if not user or user["password_hash"] != hash_password(password):
        return jsonify({"error": "Invalid credentials"}), 401

    token = create_access_token(identity=username)
    return jsonify({"access_token": token}), 200


# ---------------------------------------------------------------------------
# File routes  (all require a valid JWT)
# ---------------------------------------------------------------------------
@app.get("/files")
@jwt_required()
def list_files():
    """Return metadata for all files owned by the current user."""
    username = get_jwt_identity()
    folder = user_folder(username)

    files = []
    for name in os.listdir(folder):
        filepath = os.path.join(folder, name)
        if os.path.isfile(filepath):
            files.append(file_info(filepath))

    return jsonify({"files": files, "count": len(files)}), 200


@app.post("/files/upload")
@jwt_required()
def upload_file():
    """Upload a file (multipart/form-data, field name: 'file')."""
    username = get_jwt_identity()

    if "file" not in request.files:
        return jsonify({"error": "No file part in the request"}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "File type not allowed"}), 415

    filename = safe_filename(file.filename)
    dest = os.path.join(user_folder(username), filename)
    file.save(dest)

    return jsonify({"message": "File uploaded successfully", "filename": filename}), 201


@app.get("/files/download/<filename>")
@jwt_required()
def download_file(filename: str):
    """Download a file owned by the current user."""
    username = get_jwt_identity()
    folder = user_folder(username)
    safe = safe_filename(filename)

    if not os.path.isfile(os.path.join(folder, safe)):
        return jsonify({"error": "File not found"}), 404

    return send_from_directory(folder, safe, as_attachment=True)


@app.delete("/files/<filename>")
@jwt_required()
def delete_file(filename: str):
    """Delete a file owned by the current user."""
    username = get_jwt_identity()
    folder = user_folder(username)
    safe = safe_filename(filename)
    filepath = os.path.join(folder, safe)

    if not os.path.isfile(filepath):
        return jsonify({"error": "File not found"}), 404

    os.remove(filepath)
    return jsonify({"message": f"'{safe}' deleted successfully"}), 200


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)