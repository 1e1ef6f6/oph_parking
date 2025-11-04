# auth.py (imports)
from flask import Blueprint, render_template, redirect, url_for, flash, current_app, request
from flask_login import login_user, logout_user, current_user, login_required  # ✅ เพิ่ม login_required
from sqlalchemy import or_, func
from datetime import datetime
from extensions import db
from models import User
from forms import RegisterForm, LoginForm
from security import generate_qr_token
import hashlib  # ✅ ใช้ใน generate_secure_token

auth_bp = Blueprint("auth", __name__)

# นำข้อมูล เบอร์โทร + เลขปชช. + เวลา มาสร้าง token แบบ hash
def generate_secure_token(phone: str, citizen_id: str) -> str:
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    raw = f"{phone}-{citizen_id}-{timestamp}"
    return hashlib.sha256(raw.encode()).hexdigest()

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    form = RegisterForm()  # ✅ ต้องประกาศก่อนใช้งานทุกครั้ง

    if form.validate_on_submit():
        from sqlalchemy import func

        uname = form.username.data.strip()
        email = form.email.data.strip().lower()

        # ✅ กันซ้ำ: username และ email (ไม่แคร์ตัวพิมพ์)
        if User.query.filter(func.lower(User.username) == uname.lower()).first():
            flash("ชื่อผู้ใช้นี้มีอยู่ในระบบแล้ว", "warning")
            return render_template("register.html", form=form)

        if User.query.filter(func.lower(User.email) == email).first():
            flash("อีเมลนี้มีอยู่ในระบบแล้ว", "warning")
            return render_template("register.html", form=form)

        user = User(
            username=uname,
            email=email,
            full_name=(form.full_name.data or "").strip(),
            address=form.address.data or None,
            phone=form.phone.data or None,
            citizen_id=form.citizen_id.data or None,
            birth_date=form.birth_date.data or None,
            role="user",
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        # ออกรหัส QR ให้ผู้ใช้ใหม่
        secret = current_app.config["QR_TOKEN_SECRET"]
        user.qr_token = generate_qr_token(user.id, secret)
        db.session.commit()

        flash("สมัครสำเร็จ! เข้าสู่ระบบเพื่อใช้งาน", "success")
        return redirect(url_for("auth.login"))

    # GET หรือ validate ไม่ผ่าน → แสดงฟอร์ม
    return render_template("register.html", form=form)


# auth.py (ฟังก์ชัน login)
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        ident = form.identity.data.strip()
        # ✅ หา user จากทั้ง email หรือ username (case-insensitive)
        user = User.query.filter(
            or_(func.lower(User.email) == ident.lower(),
                func.lower(User.username) == ident.lower())
        ).first()

        if not user or not user.check_password(form.password.data):
            flash("ชื่อผู้ใช้/อีเมล หรือรหัสผ่านไม่ถูกต้อง", "danger")
            return render_template("login.html", form=form)

        if not user.is_active:
            flash("บัญชีถูกระงับการใช้งาน", "danger")
            return render_template("login.html", form=form)

        # สร้าง QR token ถ้ายังไม่มี
        if not user.qr_token:
            secret = current_app.config["QR_TOKEN_SECRET"]
            user.qr_token = generate_qr_token(user.id, secret)

        # ✅ อัปเดตเวลา login ล่าสุด
        user.last_login = datetime.utcnow()
        db.session.commit()

        login_user(user, remember=True)
        next_url = request.args.get("next")
        return redirect(next_url or url_for("dashboard"))

    return render_template("login.html", form=form)

@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("ออกจากระบบแล้ว", "info")
    return redirect(url_for("auth.login"))
