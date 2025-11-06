# forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, DateField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Optional

class RegisterForm(FlaskForm):
    username = StringField("ผู้ใช้", validators=[DataRequired(), Length(min=3, max=255)])
    email = StringField("อีเมล", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("รหัสผ่าน", validators=[DataRequired(), Length(min=6, max=64)])
    confirm = PasswordField("ยืนยันรหัสผ่าน",
                            validators=[DataRequired(), EqualTo("password", "รหัสผ่านไม่ตรงกัน")])
    full_name = StringField("ชื่อ-สกุล", validators=[DataRequired(), Length(max=120)])
    address = TextAreaField("ที่อยู่", validators=[DataRequired(), Length(max=500)])
    phone = StringField("เบอร์โทร", validators=[DataRequired(), Length(min=9, max=20)])
    citizen_id = StringField("รหัสบัตรประชาชน", validators=[DataRequired(), Length(min=13, max=13)])
    birth_date = DateField("วันเดือนปีเกิด (YYYY-MM-DD)", validators=[Optional()])
    submit = SubmitField("สมัครสมาชิก")


# ✅ เพิ่มคลาส LoginForm ที่นี่
class LoginForm(FlaskForm):
    identity = StringField("อีเมล/ผู้ใช้", validators=[DataRequired(), Length(max=255)])
    password = PasswordField("รหัสผ่าน", validators=[DataRequired()])
    submit = SubmitField("เข้าสู่ระบบ")
