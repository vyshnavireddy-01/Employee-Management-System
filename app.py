from flask import Flask, redirect, url_for
from dotenv import load_dotenv
import os

# ===============================
# LOAD ENV VARIABLES
# ===============================
load_dotenv()

# ===============================
# CREATE FLASK APP
# ===============================
app = Flask(__name__)

# Secret key for session
app.secret_key = os.getenv("SECRET_KEY", "supersecretkey")


# ===============================
# IMPORT BLUEPRINTS
# ===============================
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.employee import employee_bp

# ===============================
# REGISTER BLUEPRINTS
# ===============================
app.register_blueprint(auth_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(employee_bp)

# ===============================
# ROOT ROUTE
# ===============================
@app.route('/')
def index():
    return redirect(url_for('auth.login'))

# ===============================
# RUN SERVER
# ===============================
if __name__ == "__main__":
    app.run(debug=True)
