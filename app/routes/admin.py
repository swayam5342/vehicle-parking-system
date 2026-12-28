from flask import Blueprint, jsonify
from app.models.user import User
from app.middleware.admin import admin_required
from flask_jwt_extended import jwt_required

user_bp = Blueprint("users", __name__)

@user_bp.route("/users", methods=["GET"])
@jwt_required()      
@admin_required
def get_all_users():
    users = User.query.all()
    return jsonify([user.to_dict() for user in users]), 200
