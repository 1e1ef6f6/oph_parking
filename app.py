from flask import Flask, render_template
from flask_qrcode import QRcode
from flask_login import LoginManager, login_required, current_user
from markupsafe import Markup          # ✅ เพิ่มบรรทัดนี้
from config import Config
from models import db, User
from routes.auth import auth_bp
from routes.user import user_bp
import io, base64
import qrcode


# ✅ ฟังก์ชันสร้างภาพ QR เป็น base64 <img>
def generate_qr_base64(payload: str):
    qr = qrcode.QRCode(
        version=1,
        box_size=8,
        border=2,
        error_correction=qrcode.constants.ERROR_CORRECT_H
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    return Markup(f'<img src="data:image/png;base64,{b64}" alt="QR Code" class="img-fluid">')


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # blueprints (ลำดับไม่เคร่ง แต่ให้แน่ใจว่ามีทั้ง auth และ user)
    app.register_blueprint(user_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")

    # extensions
    db.init_app(app)
    QRcode(app)  # ใช้หรือไม่ใช้ก็ได้ เพราะเราสร้างภาพด้วย qrcode แล้ว

    login_manager = LoginManager(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # routes
    @app.route("/")
    def index():
        return render_template("layout.html")

    @app.route("/dashboard")
    @login_required
    def dashboard():
        # ป้องกันกรณีไม่มี qr_token (เช่น ข้อมูลเก่า)
        token = current_user.qr_token or ""
        qr_image = generate_qr_base64(token) if token else Markup("<div class='text-danger'>No token</div>")

        return render_template(
            "dashboard.html",
            user=current_user,
            qr_image=qr_image,
            created_time=current_user.created_at.strftime("%Y-%m-%d %H:%M:%S")
        )

    with app.app_context():
        db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
