from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash, generate_password_hash
from database import db
import random
import os
import smtplib
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


# ===============================
# OTP GENERATOR
# ===============================
def generate_otp():
    return str(random.randint(100000, 999999))


# ===============================
# SEND OTP EMAIL
# ===============================
def send_otp_email(to_email, otp, username):
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = "Login OTP - Employee Management System"
    msg["From"] = smtp_user
    msg["To"] = to_email

    html = f"""
    <html>
      <body style="font-family: Arial, sans-serif;">
        <h3>Dear {username},</h3>
        <p>Your <b>One Time Password (OTP)</b> for login is:</p>
        <h2 style="color:#2563eb;">{otp}</h2>
        <p>This OTP is valid for 5 minutes.</p>
        <p style="color:red;">Please do not share this OTP with anyone.</p>
        <br>
        <p>Regards,<br><b>Employee Management System</b></p>
      </body>
    </html>
    """

    msg.attach(MIMEText(html, "html"))

    server = smtplib.SMTP(smtp_host, smtp_port)
    server.starttls()
    server.login(smtp_user, smtp_pass)
    server.sendmail(smtp_user, to_email, msg.as_string())
    server.quit()

# ===============================
# LOGIN
# ===============================
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():

    print("LOGIN ROUTE CALLED")

    if request.method == 'POST':

        print("POST REQUEST RECEIVED")

        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()

        print("Email entered:", email)

        user = db.users.find_one({"email": email})

        print("USER FOUND:", user)

        if not user:
            print("User not found in DB")
            flash("User not found", "danger")
            return redirect(url_for('auth.login'))

        if not check_password_hash(user['password'], password):
            print("Password incorrect")
            flash("Incorrect password", "danger")
            return redirect(url_for('auth.login'))

        print("Password correct. Generating OTP...")

        # ✅ Generate OTP
        otp = generate_otp()
        print("Generated OTP:", otp)

        # Store pending user data
        session["pending_user"] = {
            "user_id": str(user["_id"]),
            "username": user["username"],
            "email": user["email"],
            "role": user["role"]
        }

        session["otp_code"] = otp
        session["otp_expiry"] = time.time() + 300  # 5 minutes

        try:
            print("Attempting to send email...")
            send_otp_email(email, otp, user["username"])
            print("Email sent successfully")

            flash("OTP sent to your email", "success")
            return redirect(url_for("auth.verify_otp"))

        except Exception as e:
            print("EMAIL ERROR:", e)
            flash("Failed to send OTP email", "danger")
            return redirect(url_for('auth.login'))

    return render_template("auth/login.html")

    

# ===============================
# VERIFY OTP
# ===============================
@auth_bp.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():

    if "otp_code" not in session:
        return redirect(url_for("auth.login"))

    if request.method == "POST":

        entered_otp = request.form.get("otp")

        if time.time() > session.get("otp_expiry", 0):
            session.clear()
            flash("OTP expired. Login again.", "danger")
            return redirect(url_for("auth.login"))

        if entered_otp == session.get("otp_code"):

            user_data = session.pop("pending_user")

            session["user_id"] = user_data["user_id"]
            session["username"] = user_data["username"]
            session["email"] = user_data["email"]
            session["role"] = user_data["role"]

            session.pop("otp_code")
            session.pop("otp_expiry")

            if session["role"] == "admin":
                return redirect(url_for("dashboard.admin_dashboard"))
            elif session["role"] == "manager":
                return redirect(url_for("dashboard.manager_dashboard"))
            else:
                return redirect(url_for("dashboard.employee_dashboard"))

        flash("Invalid OTP", "danger")
        return redirect(url_for("auth.verify_otp"))

    return render_template("auth/verify_otp.html")


# ===============================
# REGISTER
# ===============================
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        username = request.form.get('username')
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password')
        role = request.form.get('role')
        department = request.form.get('department')

        if db.users.find_one({"email": email}):
            flash("Email already exists", "danger")
            return redirect(url_for("auth.register"))

        hashed_password = generate_password_hash(password)

        db.users.insert_one({
            "username": username,
            "email": email,
            "password": hashed_password,
            "role": role,
            "department": department
        })

        flash("Account created successfully", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


# ===============================
# LOGOUT
# ===============================
@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))