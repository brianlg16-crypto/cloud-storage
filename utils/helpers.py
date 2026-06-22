import os
from werkzeug.utils import secure_filename
from config import Config

def allowed_file(filename: str) -> bool:
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS
    )

def user_folder(username: str) -> str:
    folder = os.path.join(Config.UPLOAD_FOLDER, secure_filename(username))
    os.makedirs(folder, exist_ok=True)
    return folder

def safe_filename(filename: str) -> str:
    return secure_filename(filename)

def file_info(filepath: str) -> dict:
    stat = os.stat(filepath)
    return {
        "name": os.path.basename(filepath),
        "size_bytes": stat.st_size,
        "modified_at": stat.st_mtime,
    }
