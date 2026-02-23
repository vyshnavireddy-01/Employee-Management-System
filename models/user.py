from flask_login import UserMixin
from bson import ObjectId
import bcrypt
from datetime import datetime


class User(UserMixin):
    def __init__(self, user_data):
        self.user_data = user_data

    @property
    def id(self):
        return str(self.user_data["_id"])

    @property
    def role(self):
        return self.user_data.get("role")

    @property
    def department(self):
        return self.user_data.get("department")

    @staticmethod
    def hash_password(password):
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())

    @staticmethod
    def check_password(password, hashed):
        return bcrypt.checkpw(password.encode("utf-8"), hashed)

    @staticmethod
    def create_user(db, username, email, password, role="employee", department=None):
        users = db.users

        if users.find_one({"email": email}):
            return None, "Email already exists"

        user = {
            "username": username,
            "email": email,
            "password": User.hash_password(password),
            "role": role,
            "department": department,
            "created_at": datetime.utcnow()
        }

        result = users.insert_one(user)
        user["_id"] = result.inserted_id

        return User(user), None

    @staticmethod
    def get_by_email(db, email):
        user = db.users.find_one({"email": email})
        return User(user) if user else None

    @staticmethod
    def get_by_id(db, user_id):
        try:
            user = db.users.find_one({"_id": ObjectId(user_id)})
            return User(user) if user else None
        except:
            return None
