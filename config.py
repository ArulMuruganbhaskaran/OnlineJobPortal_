import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'ojps-secret-key-2024-change-in-prod'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///jobportal.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB
    ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}
    WTF_CSRF_ENABLED = True
