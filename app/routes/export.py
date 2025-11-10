from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required,get_jwt_identity
from app.utils.export import export_reservations_csv

bp = Blueprint('export', __name__)

@bp.route('/export', methods=['POST'])
@jwt_required()
def export_reservations():
    try:
        user_id = get_jwt_identity()
        if not user_id:
            return jsonify({'error': 'user_id is required'}), 400
        result = export_reservations_csv.delay(user_id) #type: ignore

        return jsonify({'message': f'Export process started for user {user_id} and task {result.id}.'}), 202
    except Exception as e:
        return jsonify({'error': str(e)}), 500