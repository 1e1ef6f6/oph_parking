# routes/user.py
import hashlib
from datetime import datetime
from flask import Blueprint, redirect, url_for, flash
from flask_login import login_required, current_user
from models import db

user_bp = Blueprint("user", __name__)

def generate_secure_token(phone: str, citizen_id: str) -> str:
    ts = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    raw = f"{phone}-{citizen_id}-{ts}"
    return hashlib.sha256(raw.encode()).hexdigest()

@user_bp.post("/me/qr/rotate")
@login_required
def regen_qr():
    if not current_user.phone or not current_user.citizen_id:
        flash("ไม่พบข้อมูลผู้ใช้ที่จำเป็น (เบอร์โทร/บัตรประชาชน)", "danger")
        return redirect(url_for("dashboard"))

    current_user.qr_token = generate_secure_token(current_user.phone, current_user.citizen_id)
    db.session.commit()
    flash("สร้าง QR token ใหม่เรียบร้อย ✅", "success")
    return redirect(url_for("dashboard"))
