from flask import Blueprint, render_template, session, redirect, url_for, request, flash
from database import db
from bson.objectid import ObjectId

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')


def login_required():
    return session.get("user_id") is not None


def role_required(*roles):
    return session.get("role") in roles


# ===============================
# ADMIN DASHBOARD (LIST USERS)
# ===============================
@dashboard_bp.route('/admin')
def admin_dashboard():
    if not login_required() or not role_required("admin"):
        return redirect(url_for('auth.login'))

    # Get all users
    users = list(db.users.find().sort("role", 1))

    # Prepare counts for charts
    department_counts = {}
    role_counts = {}

    for user in users:
        dept = user.get("department", "N/A")
        role = user.get("role", "employee")

        department_counts[dept] = department_counts.get(dept, 0) + 1
        role_counts[role] = role_counts.get(role, 0) + 1

    return render_template(
        "dashboard/admin_dashboard.html",
        users=users,
        username=session.get("username"),
        department_counts=department_counts,
        role_counts=role_counts
    )


# ===============================
# ADMIN: CREATE USER
# ===============================
@dashboard_bp.route('/admin/users/new', methods=['GET', 'POST'])
def admin_create_user():
    if not login_required() or not role_required("admin"):
        return redirect(url_for('auth.login'))

    if request.method == 'POST':

        # ✅ DEFINE VARIABLES FIRST
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()
        role = request.form.get("role", "employee").strip()
        department = request.form.get("department", "").strip()

        # ✅ VALIDATION
        if not username or not email or not password or not department:
            flash("All fields are required.", "danger")
            return redirect(url_for("dashboard.admin_create_user"))

        # Check if email already exists
        if db.users.find_one({"email": email}):
            flash("Email already exists.", "danger")
            return redirect(url_for("dashboard.admin_create_user"))

        from werkzeug.security import generate_password_hash

        db.users.insert_one({
            "username": username,
            "email": email,
            "password": generate_password_hash(password),
            "role": role,
            "department": department
        })

        flash("User created successfully.", "success")
        return redirect(url_for("dashboard.admin_dashboard"))

    return render_template("dashboard/user_form.html", mode="create")

# ===============================
# ADMIN: EDIT USER
# ===============================
@dashboard_bp.route('/admin/users/<user_id>/edit', methods=['GET', 'POST'])
def admin_edit_user(user_id):
    if not login_required() or not role_required("admin"):
        return redirect(url_for('auth.login'))

    user = db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("dashboard.admin_dashboard"))

    if request.method == 'POST':

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        role = request.form.get("role", "employee").strip()
        department = request.form.get("department", "").strip()
        new_password = request.form.get("password", "").strip()

        # Check if email already exists for another user
        existing = db.users.find_one({
            "email": email,
            "_id": {"$ne": ObjectId(user_id)}
        })

        if existing:
            flash("Email already exists for another user.", "danger")
            return redirect(url_for("dashboard.admin_edit_user", user_id=user_id))

        update_data = {
            "username": username,
            "email": email,
            "role": role,
            "department": department
        }

        if new_password:
            from werkzeug.security import generate_password_hash
            update_data["password"] = generate_password_hash(new_password)

        db.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": update_data}
        )

        flash("User updated successfully.", "success")
        return redirect(url_for("dashboard.admin_dashboard"))

    return render_template(
        "dashboard/user_form.html",
        mode="edit",
        user=user
    )
# ===============================
# ADMIN: DELETE USER
# ===============================
@dashboard_bp.route('/admin/users/<user_id>/delete', methods=['POST'])
def admin_delete_user(user_id):
    if not login_required() or not role_required("admin"):
        return redirect(url_for('auth.login'))

    # prevent deleting self
    if str(session.get("user_id")) == str(user_id):
        flash("You cannot delete your own account.", "danger")
        return redirect(url_for("dashboard.admin_dashboard"))

    db.users.delete_one({"_id": ObjectId(user_id)})
    flash("User deleted successfully.", "success")
    return redirect(url_for("dashboard.admin_dashboard"))


# ===============================
# MANAGER DASHBOARD (VIEW ONLY)
# ===============================
@dashboard_bp.route('/manager')
def manager_dashboard():

    employees = list(db.users.find({"role": "employee"}))

    department_counts = {}

    for emp in employees:
        dept = emp.get("department", "N/A")
        department_counts[dept] = department_counts.get(dept, 0) + 1

    return render_template(
        "dashboard/manager_dashboard.html",
        employees=employees,
        department_counts=department_counts
    )
# ===============================
# EMPLOYEE DASHBOARD (PROFILE)
# ===============================
@dashboard_bp.route('/employee')
def employee_dashboard():
    if not login_required() or not role_required("employee"):
        return redirect(url_for('auth.login'))

    user = db.users.find_one({"_id": ObjectId(session.get("user_id"))})
    return render_template("dashboard/employee_dashboard.html", user=user)
