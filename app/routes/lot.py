from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app import db
from app.middleware.admin import admin_required
from app.models.parking_lot import ParkingLot
from app.models.parking_spot import ParkingSpot

bp = Blueprint('parking', __name__)


@bp.route('/lots', methods=['GET'])
@jwt_required()
def get_available_lots():
    try:
        lots = ParkingLot.query.all()
        lots_data = []
        for lot in lots:
            lot_dict = lot.to_dict()
            lots_data.append(lot_dict)
        
        return jsonify({'parking_lots': lots_data}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('/lots', methods=['POST'])
@jwt_required()
@admin_required
def add_lot():
    """Add a new parking lot (admin only)"""
    try:
        data = request.get_json()
        required_fields = ['prime_location_name', 'price', 'address', 'pincode', 'number_of_spots']
        if not all(field in data for field in required_fields):
            return jsonify({'error': 'Missing required fields'}), 400
        lot = ParkingLot(
            prime_location_name=data['prime_location_name'], # type:ignore
            price=data['price'],# type:ignore
            address=data['address'],# type:ignore
            pincode=data['pincode'],# type:ignore
            number_of_spots=data['number_of_spots'] # type:ignore
        )
        db.session.add(lot)
        db.session.flush()
        
        spots = [
            ParkingSpot(lot_id=lot.id, spot_number=i + 1, status='A')  # type:ignore
            for i in range(lot.number_of_spots)
        ]
        db.session.add_all(spots)
        db.session.commit()
        return jsonify({'message': 'Parking lot added successfully', 'lot': lot.to_dict(include_spots=True)}), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@bp.route('/lots/<int:lot_id>', methods=['DELETE'])
@jwt_required()
@admin_required
def delete_lot(lot_id):
    """Delete a parking lot (only if no spot is occupied)"""
    try:
        lot = ParkingLot.query.get(lot_id)
        if not lot:
            return jsonify({'error': 'Parking lot not found'}), 404

        occupied_spots = any(spot.status != 'A' for spot in lot.spots)
        if occupied_spots:
            return jsonify({'error': 'Cannot delete. Some spots are occupied.'}), 400

        db.session.delete(lot)
        db.session.commit()
        return jsonify({'message': 'Parking lot deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@bp.route('/lots/<int:lot_id>', methods=['GET'])
@jwt_required()
def get_lot_details(lot_id):
    """Get specific parking lot details"""
    try:
        lot = ParkingLot.query.get(lot_id)
        if not lot:
            return jsonify({'error': 'Parking lot not found'}), 404
        
        return jsonify({'parking_lot': lot.to_dict(include_spots=True)}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@bp.route('/lots/<int:lot_id>', methods=['PUT'])
@jwt_required()
@admin_required
def update_lot(lot_id):
    """Update parking lot details (admin only)"""
    try:
        lot = ParkingLot.query.get(lot_id)
        if not lot:
            return jsonify({'error': 'Parking lot not found'}), 404

        data = request.get_json()
        allowed_fields = ['prime_location_name', 'price', 'address', 'pincode', 'number_of_spots']

        for field in allowed_fields:
            if field in data:
                setattr(lot, field, data[field])
        if 'number_of_spots' in data:
            current_count = len(lot.spots)
            new_count = data['number_of_spots']

            if new_count > current_count:
                new_spots = [
                    ParkingSpot(lot_id=lot.id, spot_number=i + 1, status='A') # type:ignore
                    for i in range(current_count, new_count)
                ]
                db.session.add_all(new_spots)
            elif new_count < current_count:
                extra_spots = (
                    ParkingSpot.query.filter_by(lot_id=lot.id, status='A')
                    .order_by(ParkingSpot.spot_number.desc())
                    .limit(current_count - new_count)
                    .all()
                )
                if len(extra_spots) < (current_count - new_count):
                    return jsonify({'error': 'Cannot reduce spots, some are occupied'}), 400
                for spot in extra_spots:
                    db.session.delete(spot)

        db.session.commit()
        return jsonify({'message': 'Parking lot updated successfully', 'lot': lot.to_dict(include_spots=False)}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
