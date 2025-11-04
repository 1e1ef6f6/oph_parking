# models.py
from datetime import datetime, date
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db

# ---------- User ----------
class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username   = db.Column(db.String(50), unique=True, nullable=True, index=True)
    last_login = db.Column(db.DateTime, nullable=True, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=True, index=True)

    address = db.Column(db.String(500), nullable=True)
    phone = db.Column(db.String(20), nullable=True, index=True)
    citizen_id = db.Column(db.String(13), nullable=True, index=True)
    birth_date = db.Column(db.Date, nullable=True)

    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user", index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    qr_token = db.Column(db.String(255), nullable=True, index=True)

    sessions = db.relationship(
        "ParkingSession", back_populates="user", cascade="all, delete-orphan"
    )

    @property
    def is_employee(self):
        return self.role in ("employee", "admin")

    # password helpers
    def set_password(self, raw: str) -> None:
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw: str) -> bool:
        return check_password_hash(self.password_hash, raw)


# ---------- ParkingSession ----------
class ParkingSession(db.Model):
    __tablename__ = "parking_sessions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    start_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    end_time = db.Column(db.DateTime, nullable=True, index=True)
    status = db.Column(db.String(20), nullable=False, default="active", index=True)  # active|closed

    user = db.relationship("User", back_populates="sessions")

    @property
    def is_active(self):
        return self.end_time is None and self.status == "active"

    def close(self, when: datetime):
        """ปิดเซสชัน + คิดค่าจอด 15 บาท/ชม. (คิดตามนาที ปัดขึ้นเป็นบาท)"""
        import math
        self.end_time = when
        self.status = "closed"
        minutes = max(1, int((self.end_time - self.start_time).total_seconds() // 60))
        fee = math.ceil(minutes * (15 / 60))
        return minutes, fee
