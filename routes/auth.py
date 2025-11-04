# auth.py (ส่วน import ด้านบน)
from flask import Blueprint, render_template, redirect, url_for, flash, current_app, request
from flask_login import login_user, logout_user, current_user, login_required
from extensions import db                         # ✅ ใช้ db จาก extensions เท่านั้น
from models import User
from forms import RegisterForm, LoginForm
from security import generate_qr_token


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

        user = User(
            email=form.email.data.lower(),
            full_name=form.full_name.data.strip(),
            address=form.address.data.strip(),
            phone=form.phone.data.strip(),
            citizen_id=form.citizen_id.data.strip(),
            birth_date=form.birth_date.data,
            qr_token="__pending__",
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()  # ได้ user.id โดยยังไม่ commit

        # ✅ สร้าง token แบบสุ่ม + ผูก user.id (ไม่เปิดเผย id)
        secret = current_app.config["QR_TOKEN_SECRET"]
        token = generate_qr_token(user.id, secret)
        user.qr_token = token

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

        # ✅ สร้าง QR token ถ้ายังไม่มี (ทั้ง user/employee/admin)
        if not user.qr_token:
            secret = current_app.config["QR_TOKEN_SECRET"]
            user.qr_token = generate_qr_token(user.id, secret)
            db.session.commit()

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
