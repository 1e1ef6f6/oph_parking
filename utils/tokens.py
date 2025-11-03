# utils/tokens.py
import secrets
from datetime import datetime, timedelta
from models import db, QrToken

QR_TOKEN_BYTES = 32        # ปรับได้ (32 bytes ~ 43 ตัวอักษรเมื่อ urlsafe)
QR_TOKEN_TTL_SECONDS = None  # อายุ 86400 = 24 ชม. (ปรับได้), ถ้าไม่อยากมีอายุให้ตั้งเป็น None

def generate_secure_token_random(nbytes: int = QR_TOKEN_BYTES) -> str:
    return secrets.token_urlsafe(nbytes)

def create_qr_token_for_user(user_id: int, ttl_seconds: int | None = QR_TOKEN_TTL_SECONDS) -> QrToken:
    token = generate_secure_token_random()
    expires_at = None
    if ttl_seconds:
        expires_at = datetime.utcnow() + timedelta(seconds=ttl_seconds)

    qr = QrToken(user_id=user_id, token=token, expires_at=expires_at)
    db.session.add(qr)
    # ไม่ commit ที่นี่เพื่อให้ caller คุม transaction เอง
    return qr

def verify_qr_token(token: str) -> QrToken | None:
    qr = QrToken.query.filter_by(token=token).first()
    if not qr:
        return None
    return qr if qr.is_active() else None

def revoke_qr_token(token: str) -> bool:
    qr = QrToken.query.filter_by(token=token).first()
    if not qr:
        return False
    qr.revoked = True
    db.session.commit()
    return True
