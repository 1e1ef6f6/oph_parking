import os
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(BASE_DIR, 'instance/parking.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    QR_TOKEN_SECRET = os.environ.get("QR_TOKEN_SECRET", "dev-qr-secret-change-me")