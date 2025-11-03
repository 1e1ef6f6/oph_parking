import uuid
from flask import Blueprint, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from models import db
from security import generate_qr_token

user_bp = Blueprint("user", __name__)

@user_bp.post("/me/qr/rotate")
@login_required
def rotate_qr():
    secret = current_app.config["QR_TOKEN_SECRET"]
    current_user.qr_token = generate_qr_token(current_user.id, secret)
    db.session.commit()
    flash("สร้าง QR token ใหม่เรียบร้อย", "success")
    return redirect(url_for("dashboard"))
