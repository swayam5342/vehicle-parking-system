from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.user import User
from app.utils.valid import  is_valid_username, is_valid_email, is_strong_password

profile_bp = Blueprint('profile', __name__)


@profile_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get user profile details"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({'user': user.to_dict()}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@profile_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update user profile"""
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        data = request.get_json() or {}

        # Validate and update username
        if 'username' in data:
            if not is_valid_username(data['username']):
                return jsonify({'error': 'Invalid username. Use letters, numbers, and underscores only.'}), 400
            existing_user = User.query.filter_by(username=data['username']).first()
            if existing_user and (str(existing_user.id) != user_id):
                return jsonify({'error': 'Username already in use'}), 409
            user.username = data['username']

        # Validate and update email
        if 'email' in data:
            if not is_valid_email(data['email']):
                return jsonify({'error': 'Invalid email format.'}), 400
            existing_user = User.query.filter_by(email=data['email']).first()
            if existing_user and (str(existing_user.id) != user_id):
                return jsonify({'error': 'Email already in use'}), 409
            user.email = data['email']

        # Validate and update password
        if 'password' in data and data['password']:
            if not is_strong_password(data['password']):
                return jsonify({'error': 'Weak password. Must contain upper, lower, number, special char, and be at least 8 chars long.'}), 400
            user.set_password(data["password"])

        if 'pincode' in data and data['pincode']:
            user.pincode = data['pincode']

        db.session.commit()
        return jsonify({
            'message': 'Profile updated successfully',
            'user': user.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

