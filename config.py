import os
import urllib.parse
from dotenv import load_dotenv

load_dotenv()


def _parse_database_url(url):
    """Parse a DATABASE_URL (mysql://user:pass@host:port/db) into DB_* settings."""
    result = {}
    if not url:
        return result
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme.startswith('mysql'):
        result['DB_HOST'] = parsed.hostname or '127.0.0.1'
        result['DB_PORT'] = parsed.port or 3306
        result['DB_USER'] = urllib.parse.unquote(parsed.username or 'root')
        result['DB_PASSWORD'] = urllib.parse.unquote(parsed.password or '')
        result['DB_NAME'] = (parsed.path or '/shopsphere_db').lstrip('/') or 'shopsphere_db'
    return result


class Config:
    _db_from_url = _parse_database_url(os.environ.get('DATABASE_URL'))

    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    # DATABASE_URL takes precedence over individual DB_* settings when present.
    if _db_from_url:
        DB_HOST = _db_from_url.get('DB_HOST', '127.0.0.1')
        DB_PORT = int(_db_from_url.get('DB_PORT', 3306))
        DB_USER = _db_from_url.get('DB_USER', 'root')
        DB_PASSWORD = _db_from_url.get('DB_PASSWORD', '')
        DB_NAME = _db_from_url.get('DB_NAME', 'shopsphere_db')
    else:
        DB_HOST = os.environ.get('DB_HOST', '127.0.0.1')
        DB_PORT = int(os.environ.get('DB_PORT', 3306))
        DB_USER = os.environ.get('DB_USER', 'root')
        DB_PASSWORD = os.environ.get('DB_PASSWORD', '')
        DB_NAME = os.environ.get('DB_NAME', 'shopsphere_db')
    DB_SSL = os.environ.get('DB_SSL', 'false').lower() in ('1', 'true', 'yes')
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}