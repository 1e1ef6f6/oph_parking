# routes/scan.py
from flask import Blueprint, render_template, request, jsonify
from security import employee_required

scan_bp = Blueprint("scan", __name__, url_prefix="/scan-qr")

@scan_bp.get("")
@employee_required
def page():
    return render_template("scan_qr.html")

@scan_bp.post("/submit")
@employee_required
def submit():
    data = request.get_json(silent=True) or {}
    payload = data.get("text", "")
    # TODO: ประมวลผล/บันทึก payload เช่นค้นหาตั๋ว/บิล/รายการจอด ฯลฯ
    return jsonify({"ok": True, "received": payload})
