# models.py
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db  # ใช้ db จาก extensions เท่านั้น

class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=True, index=True)
    address = db.Column(db.String(500), nullable=True)
    phone = db.Column(db.String(20), nullable=True, index=True)
    citizen_id = db.Column(db.String(13), nullable=True, index=True)
    birth_date = db.Column(db.Date, nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user", index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)

    # เก็บโทเคน QR ไว้ที่ตาราง users (ให้สอดคล้องกับโค้ดปัจจุบัน)
    qr_token = db.Column(db.String(255), nullable=True, index=True)

    @property
    def is_employee(self):
        return self.role in ("employee", "admin")

    # เมธอดจัดการรหัสผ่าน
    def set_password(self, raw: str):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw: str) -> bool:
        return check_password_hash(self.password_hash, raw)
