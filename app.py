from flask import Flask, render_template
from markupsafe import Markup
from config import Config
from extensions import db, login_manager
from models import User
import io, base64, qrcode, os
from werkzeug.security import generate_password_hash
from security import generate_qr_token  # ✅ ใช้ก่อน seed ได้

def generate_qr_base64(payload: str):
    qr = qrcode.QRCode(version=1, box_size=8, border=2,
                       error_correction=qrcode.constants.ERROR_CORRECT_H)
    qr.add_data(payload); qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO(); img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    return Markup(f'<img src="data:image/png;base64,{b64}" alt="QR Code" class="img-fluid">')

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # import และ register blueprints...
    from routes.auth import auth_bp
    from routes.user import user_bp
    from routes.scan import scan_bp
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(user_bp)
    app.register_blueprint(scan_bp)

    # ✅ ทุกอย่างที่แตะฐานข้อมูล/Model ต้องอยู่ใน app_context
    from werkzeug.security import generate_password_hash
    from security import generate_qr_token
    import os

    with app.app_context():
        db.create_all()

        # ✅ seed admin คนแรกใน context นี้เท่านั้น
        if not User.query.filter_by(role="admin").first():
            email = os.getenv("ADMIN_EMAIL", "suwannaphum.ins@gmail.com")
            password = os.getenv("ADMIN_PASSWORD", "admin123")

            admin = User(username="admin", email=email, role="admin")
            admin.password_hash = generate_password_hash(password)
            db.session.add(admin)
            db.session.flush()  # เพื่อให้มี admin.id

            secret = app.config["QR_TOKEN_SECRET"]
            admin.qr_token = generate_qr_token(admin.id, secret)
            db.session.commit()
            print(f"[seed] admin สร้างแล้ว: {email} / {password}")

    @app.route("/")
    def index():
        return render_template("layout.html")

    from flask_login import login_required, current_user
    @app.route("/dashboard")
    @login_required
    def dashboard():
        # ถ้ายังไม่มีโทเคน ให้สร้างใน context ปัจจุบันทันที
        if not current_user.qr_token:
            secret = app.config["QR_TOKEN_SECRET"]
            current_user.qr_token = generate_qr_token(current_user.id, secret)
            db.session.commit()
        qr_image = generate_qr_base64(current_user.qr_token)
        return render_template("dashboard.html", user=current_user, qr_image=qr_image)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=5000, host="0.0.0.0")
