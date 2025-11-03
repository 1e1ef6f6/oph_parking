# routes/auth.py
import hashlib
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, login_required, logout_user, current_user
from models import db, User
from forms import RegisterForm, LoginForm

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

    form = RegisterForm()
    if form.validate_on_submit():
        # ตรวจอีเมลซ้ำ
        if User.query.filter_by(email=form.email.data.lower()).first():
            flash("อีเมลนี้มีอยู่ในระบบแล้ว", "warning")
            return render_template("register.html", form=form)

        token = generate_secure_token(form.phone.data, form.citizen_id.data)

        user = User(
            email=form.email.data.lower(),
            full_name=(form.full_name.data or "").strip(),
            address=(form.address.data or "").strip(),
            phone=(form.phone.data or "").strip(),
            citizen_id=(form.citizen_id.data or "").strip(),
            birth_date=form.birth_date.data,   # DateField -> date object
            qr_token=token,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        flash("สมัครสำเร็จ! ล็อกอินเพื่อดู QR ของคุณ", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html", form=form)

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if not user or not user.check_password(form.password.data):
            flash("อีเมลหรือรหัสผ่านไม่ถูกต้อง", "danger")
            return render_template("login.html", form=form)
        if not user.is_active:
            flash("บัญชีถูกระงับการใช้งาน", "danger")
            return render_template("login.html", form=form)

        login_user(user, remember=True)
        flash("เข้าสู่ระบบสำเร็จ", "success")
        next_url = request.args.get("next")
        return redirect(next_url or url_for("dashboard"))

    return render_template("login.html", form=form)

@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("ออกจากระบบแล้ว", "info")
    return redirect(url_for("auth.login"))
