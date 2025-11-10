from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
from app import db
from app.middleware.admin import admin_required
from app.models.parking_spot import ParkingSpot
from app.models.reservation import Reservation

bp = Blueprint('spots', __name__, url_prefix='/api/spots')



@bp.route('/<int:spot_id>', methods=['GET'])
@jwt_required()
def get_spot_details(spot_id):
    """Get specific parking spot details"""
    try:
        spot = ParkingSpot.query.get(spot_id)
        if not spot:
            return jsonify({'error': 'Parking spot not found'}), 404
        return jsonify({'spot': spot.to_dict()}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@bp.route('/<int:spot_id>', methods=['DELETE'])
@jwt_required()
@admin_required
def delete_spot(spot_id):
    try:
        spot = ParkingSpot.query.get(spot_id)
        if not spot:
            return jsonify({'error': 'Parking spot not found'}), 404
        active_reservation = Reservation.query.filter_by(
            spot_id=spot.id,
            check_out=False
        ).first()
        if active_reservation:
            return jsonify({'error': 'Cannot delete. Spot has active reservation.'}), 400

        db.session.delete(spot)
        db.session.commit()
        return jsonify({'message': 'Parking spot deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
