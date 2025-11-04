# routes/admin.py
from flask import Blueprint, render_template, redirect, url_for, request, abort, flash
from flask_login import current_user
from extensions import db
from models import User
from security import roles_required

admin = Blueprint("admin", __name__, url_prefix="/admin")

@admin.get("/users")
@roles_required("admin")
def users():
    all_users = User.query.order_by(User.id).all()
    return render_template("admin_users.html", users=all_users)

@admin.post("/users/<int:user_id>/role")
@roles_required("admin")
def set_role(user_id):
    u = User.query.get_or_404(user_id)
    new_role = request.form.get("role")
    if new_role not in ["user","employee","admin"]:
        abort(400)
    u.role = new_role
    db.session.commit()
    flash(f"เปลี่ยนสิทธิ์ {u.email} -> {new_role} แล้ว", "success")
    return redirect(url_for("admin.users"))
