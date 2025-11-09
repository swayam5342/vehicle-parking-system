from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.parking_lot import ParkingLot
from app.models.parking_spot import ParkingSpot

bp = Blueprint('parking', __name__, url_prefix='/api/parking')

# ==================== Parking Lot Routes ====================

@bp.route('/lots', methods=['GET'])
@jwt_required()
def get_available_lots():
    """Get all available parking lots"""
    try:
        lots = ParkingLot.query.filter_by(is_active=True).all()
        
        # Add availability information
        lots_data = []
        for lot in lots:
            lot_dict = lot.to_dict()
            lot_dict['has_available_spots'] = lot.get_available_spots_count() > 0
            lots_data.append(lot_dict)
        
        return jsonify({'parking_lots': lots_data}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/lots/<int:lot_id>', methods=['GET'])
@jwt_required()
def get_lot_details(lot_id):
    """Get specific parking lot details"""
    try:
        lot = ParkingLot.query.get(lot_id)
        
        if not lot or not lot.is_active:
            return jsonify({'error': 'Parking lot not found'}), 404
        
        return jsonify({'parking_lot': lot.to_dict(include_spots=False)}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== Parking Spot Routes ====================

@bp.route('/lots/<int:lot_id>/spots', methods=['GET'])
@jwt_required()
def get_lot_spots(lot_id):
    """Get all spots in a parking lot"""
    try:
        lot = ParkingLot.query.get(lot_id)
        if not lot or not lot.is_active:
            return jsonify({'error': 'Parking lot not found'}), 404
        
        spots = ParkingSpot.query.filter_by(lot_id=lot_id).all()
        
        return jsonify({
            'parking_lot': lot.to_dict(),
            'spots': [spot.to_dict() for spot in spots]
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/spots/<int:spot_id>', methods=['GET'])
@jwt_required()
def get_spot_details(spot_id):
    """Get specific parking spot details"""
    try:
        spot = ParkingSpot.query.get(spot_id)
        
        if not spot:
            return jsonify({'error': 'Parking spot not found'}), 404
        
        return jsonify({
            'spot': spot.to_dict(include_reservation=True)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/spots/available', methods=['GET'])
@jwt_required()
def get_available_spots():
    """Get all available spots across all lots"""
    try:
        lot_id = request.args.get('lot_id', type=int)
        
        query = ParkingSpot.query.filter_by(status='A')
        
        if lot_id:
            query = query.filter_by(lot_id=lot_id)
        
        spots = query.all()
        
        return jsonify({
            'available_spots': [spot.to_dict() for spot in spots],
            'count': len(spots)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500