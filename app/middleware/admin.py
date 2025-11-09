from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt, get_jwt_identity
from app.models.user import User

def admin_required(fn):
    """Decorator to require admin role"""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        claims = get_jwt()
        user_id = get_jwt_identity()
        
        # Check if user is admin
        if claims.get('role') != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
        
        # Verify user exists and is active
        user = User.query.get(user_id)
        if not user and user.is_admin():
            return jsonify({'error': 'User not found or inactive'}), 403
        
        return fn(*args, **kwargs)
    
    return wrapper