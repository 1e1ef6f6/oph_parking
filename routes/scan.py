# routes/scan.py
from flask import Blueprint, render_template, request, jsonify
from security import roles_required
from extensions import db
from models import User, ParkingSession
from datetime import datetime
from mqtt_client import open_gate  # ฟังก์ชันที่ไป publish MQTT

scan_bp = Blueprint("scan", __name__, url_prefix="/scan-qr")


@scan_bp.get("")
@roles_required("employee", "admin")
def page():
    # หน้าเว็บที่มีกล้อง / ปุ่มสแกน / ปุ่มเปิดไม้กั้น
    return render_template("scan_qr.html")


@scan_bp.post("/submit", endpoint="submit_qr")
@roles_required("employee", "admin")
def submit():
    """
    รับ payload จากตัวอ่าน QR
    ตัดสินว่าเป็น entry หรือ exit
    - entry: ถ้า auto_open == True → ส่งคำสั่งเปิดไม้กั้นทันที
    - exit: ให้พนักงานกดปุ่มเปิดเองตาม requirement
    """
    data = request.get_json(silent=True) or {}
    payload = (data.get("text") or "").strip()
    source = (data.get("source") or "unknown").strip()
    auto_open = bool(data.get("auto_open", False))  # ถ้าอยากให้หน้าบ้านส่งมาด้วย

    if not payload:
        return jsonify({"ok": False, "error": "empty_payload"}), 400

    # หา user จาก qr_token ก่อน
    user = User.query.filter_by(qr_token=payload).first()
    if not user:
        # เผื่อกรณี payload เป็น email (ใช้ตอนทดสอบ)
        user = User.query.filter_by(email=payload).first()

    if not user:
        return jsonify({
            "ok": False,
            "error": "user_not_found",
            "received": payload
        }), 404

    now = datetime.utcnow()

    # หา session ที่ยัง active อยู่ (ถือว่าเป็น "ขาออก" ถ้ามี)
    active = (ParkingSession.query
              .filter_by(user_id=user.id, status="active")
              .filter(ParkingSession.end_time.is_(None))
              .first())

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
            # ฝั่งออก: ตาม requirement ให้พนักงานเป็นคนกดเปิดเอง
            "gate_action": {
                "label": "เปิดไม้กั้นทางออก",
                "enabled": True,
                "endpoint": "/scan-qr/open-exit-gate"
            },
            "meta": {
                "source": source
            }
        }
        return jsonify(resp), 200

    else:
        # ============ สแกน "ขาเข้า" ============
        ps = ParkingSession(user_id=user.id, start_time=now, status="active")
        db.session.add(ps)
        db.session.commit()

        # ถ้าเลือกโหมด auto_open → สแกนสำเร็จแล้วเปิดไม้กั้นเลย
        if auto_open:
            # topic นี้คุณเปลี่ยนชื่อได้ตามที่ตั้งใน ESP32
            open_gate("gate/entry1/cmd", duration=3)
            gate_info = {
                "label": "เปิดไม้กั้นทางเข้า (เปิดให้อัตโนมัติแล้ว)",
                "enabled": False,
                "endpoint": None,
                "auto_opened": True
            }
        else:
            gate_info = {
                "label": "เปิดไม้กั้นทางเข้า",
                "enabled": True,
                "endpoint": "/scan-qr/open-entry-gate",
                "auto_opened": False
            }

        resp = {
            "ok": True,
            "action": "entry",
            "user": user.full_name or user.email,
            "entry_time_utc": ps.start_time.isoformat(sep=" ", timespec="seconds"),
            "gate_action": gate_info,
            "meta": {
                "source": source
            }
        }
        return jsonify(resp), 200


@scan_bp.post("/open-entry-gate")
@roles_required("employee", "admin")
def open_entry_gate():
    """
    ปุ่มให้พนักงานกดเปิดไม้กั้นทางเข้า (Entry)
    ใช้ทั้งกรณีที่ไม่เปิด auto หรืออยากเปิดซ้ำ
    """
    # ตรงนี้จะเช็คอย่างอื่นเพิ่ม เช่น auth, logging, session_id ฯลฯ ก็ได้
    open_gate("gate/entry1/cmd", duration=6)
    return jsonify({"ok": True, "gate": "entry", "duration": 3})


@scan_bp.post("/open-exit-gate")
@roles_required("employee", "admin")
def open_exit_gate():
    """
    ปุ่มให้พนักงานกดเปิดไม้กั้นทางออก (Exit)
    ตาม requirement exit = manual only
    """
    open_gate("gate/exit1/cmd", duration=6)
    return jsonify({"ok": True, "gate": "exit", "duration": 3})


@scan_bp.get("/logs")
@roles_required("employee", "admin")
def logs():
    """
    ดู log ล่าสุด 50 รายการ เผื่อ debug
    """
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
