# routes/scan.py
from flask import Blueprint, render_template, request, jsonify, abort
from flask_login import login_required
from security import roles_required  # หรือ employee_required ตามที่คุณมี
from extensions import db
from models import User, ParkingSession
from datetime import datetime

scan_bp = Blueprint("scan", __name__, url_prefix="/scan-qr")

@scan_bp.get("")
@roles_required("employee","admin")
def page():
    return render_template("scan_qr.html")

@scan_bp.post("/submit", endpoint="submit_qr")
@roles_required("employee","admin")
def submit():
    data = request.get_json(silent=True) or {}
    payload = (data.get("text") or "").strip()
    source = data.get("source") or "unknown"

    if not payload:
        return jsonify({"ok": False, "error": "empty_payload"}), 400

    # หา user จาก qr_token
    user = User.query.filter_by(qr_token=payload).first()
    if not user:
        # เผื่อ payload เป็น email (ใช้ตอนทดสอบ)
        user = User.query.filter_by(email=payload).first()

    if not user:
        return jsonify({"ok": False, "error": "user_not_found", "received": payload}), 404

    now = datetime.utcnow()

    # หาว่ามี session ค้างอยู่ไหม
    active = ParkingSession.query.filter_by(user_id=user.id, status="active").filter(ParkingSession.end_time.is_(None)).first()

    if active:
        # ============ สแกน "ขาออก" ============
        minutes, fee = active.close(now)
        db.session.commit()

        resp = {
            "ok": True,
            "action": "exit",
            "user": user.full_name or user.email,
            "entry_time_utc": active.start_time.isoformat(sep=" ", timespec="seconds"),
            "exit_time_utc": active.end_time.isoformat(sep=" ", timespec="seconds"),
            "minutes": minutes,
            "human_duration": f"{minutes//60} ชม. {minutes%60} นาที",
            "fee_baht": fee,
            # ปุ่มเปิดไม้กั้น (mock)
            "gate_action": {"label": "เปิดไม้กั้น (จำลอง)", "enabled": True}
        }
        return jsonify(resp), 200
    else:
        # ============ สแกน "ขาเข้า" ============
        ps = ParkingSession(user_id=user.id, start_time=now, status="active")
        db.session.add(ps)
        db.session.commit()

        resp = {
            "ok": True,
            "action": "entry",
            "user": user.full_name or user.email,
            "entry_time_utc": ps.start_time.isoformat(sep=" ", timespec="seconds"),
            # สำหรับหน้า “รายการล่าสุด”
            "gate_action": {"label": "เปิดไม้กั้น (จำลอง)", "enabled": True}
        }
        return jsonify(resp), 200

# (ทางเลือก) ดู log ล่าสุดง่าย ๆ
@scan_bp.get("/logs")
@roles_required("employee","admin")
def logs():
    rows = (ParkingSession.query
            .order_by(ParkingSession.id.desc())
            .limit(50).all())
    out = []
    for r in rows:
        out.append({
            "id": r.id,
            "user": (r.user.full_name or r.user.email),
            "start": r.start_time.isoformat(sep=" ", timespec="seconds"),
            "end": r.end_time.isoformat(sep=" ", timespec="seconds") if r.end_time else None,
            "status": r.status
        })
    return jsonify(out)
