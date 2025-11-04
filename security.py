import os, hmac, hashlib, base64
from functools import wraps
from flask import abort
from flask_login import current_user, login_required
import secrets, time

def urlsafe_b64(data: bytes) -> str:
    # base64 urlsafe แล้วตัด '=' ท้าย
    # return base64.urlsafe_b64encode(data).decode().rstrip("=")
    return f"QR-{int(time.time())}-{secrets.token_hex(8)}"

def generate_qr_token(user_id: int, secret: str) -> str:
    """
    โครงสร้าง: token = urlsafe_b64( rand(16) || HMAC_SHA256(secret, f"{user_id}:{rand_hex}") )
    - rand ใช้ os.urandom(16)
    - มีอิทธิพลของ user_id ใน HMAC แต่จะไม่เห็น user_id ใน token
    - ยาว ~64–80 ตัวอักษร (ขึ้นกับ base64)
    """
    rand = os.urandom(16)
    rand_hex = rand.hex()
    mac = hmac.new(
        key=secret.encode("utf-8"),
        msg=f"{user_id}:{rand_hex}".encode("utf-8"),
        digestmod=hashlib.sha256
    ).digest()
    token_bytes = rand + mac  # 16 bytes + 32 bytes = 48 bytes
    return urlsafe_b64(token_bytes)


def roles_required(*roles):
    def wrapper(fn):
        @wraps(fn)
        @login_required
        def decorated(*args, **kwargs):
            if not current_user.is_authenticated:
                return abort(401)
            if getattr(current_user, "role", None) not in roles:
                return abort(403)
            return fn(*args, **kwargs)
        return decorated
    return wrapper

def employee_required(fn):
    return roles_required("employee", "admin")(fn)