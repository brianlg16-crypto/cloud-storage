import os
import hashlib
from werkzeug.utils import secure_filename
from cloud_storage.config import Config


def allowed_file(filename: str) -> bool:
    """Check that the file has an allowed extension."""
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS
    )


def user_folder(username: str) -> str:
    """Return (and create if needed) a private folder for the user."""
    folder = os.path.join(Config.UPLOAD_FOLDER, secure_filename(username))
    os.makedirs(folder, exist_ok=True)
    return folder


def safe_filename(filename: str) -> str:
    """Sanitize a filename."""
    return secure_filename(filename)


def file_info(filepath: str) -> dict:
    """Return metadata for a single file."""
    stat = os.stat(filepath)
    return {
        "name": os.path.basename(filepath),
        "size_bytes": stat.st_size,
        "modified_at": stat.st_mtime,
    }