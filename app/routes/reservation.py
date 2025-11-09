from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models.parking_lot import ParkingLot
from app.models.parking_spot import ParkingSpot
from app.models.reservation import Reservation

bp = Blueprint('reservation', __name__, url_prefix='/api/reservations')

# ==================== Reservation Management ====================

@bp.route('/', methods=['POST'])
@jwt_required()
def create_reservation():
    """Create a new parking reservation"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data or 'lot_id' not in data:
            return jsonify({'error': 'lot_id is required'}), 400
        
        lot_id = data['lot_id']
        
        # Check if user already has an active reservation
        active_reservation = Reservation.query.filter_by(
            user_id=user_id,
            is_active=True
        ).first()
        
        if active_reservation:
            return jsonify({
                'error': 'You already have an active reservation',
                'reservation': active_reservation.to_dict(include_relations=True)
            }), 400
        
        # Check if lot exists
        lot = ParkingLot.query.get(lot_id)
        if not lot or not lot.is_active:
            return jsonify({'error': 'Parking lot not found'}), 404
        
        # Find first available spot
        available_spot = ParkingSpot.query.filter_by(
            lot_id=lot_id,
            status='A'
        ).first()
        
        if not available_spot:
            return jsonify({'error': 'No available spots in this parking lot'}), 400
        
        # Create reservation
        reservation = Reservation(
            spot_id=available_spot.id,
            user_id=user_id,
            vehicle_number=data.get('vehicle_number'),
            remarks=data.get('remarks')
        )
        
        # Mark spot as occupied
        available_spot.mark_occupied()
        
        db.session.add(reservation)
        db.session.commit()
        
        return jsonify({
            'message': 'Parking spot reserved successfully',
            'reservation': reservation.to_dict(include_relations=True)
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/', methods=['GET'])
@jwt_required()
def get_user_reservations():
    """Get all reservations for the current user"""
    try:
        user_id = get_jwt_identity()
        
        # Optional filters
        is_active = request.args.get('active', type=lambda x: x.lower() == 'true')
        limit = request.args.get('limit', type=int)
        
        query = Reservation.query.filter_by(user_id=user_id)
        
        if is_active is not None:
            query = query.filter_by(is_active=is_active)
        
        query = query.order_by(Reservation.parking_timestamp.desc())
        
        if limit:
            query = query.limit(limit)
        
        reservations = query.all()
        
        return jsonify({
            'reservations': [r.to_dict(include_relations=True) for r in reservations],
            'count': len(reservations)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:reservation_id>', methods=['GET'])
@jwt_required()
def get_reservation_details(reservation_id):
    """Get specific reservation details"""
    try:
        user_id = get_jwt_identity()
        
        reservation = Reservation.query.filter_by(
            id=reservation_id,
            user_id=user_id
        ).first()
        
        if not reservation:
            return jsonify({'error': 'Reservation not found'}), 404
        
        return jsonify({
            'reservation': reservation.to_dict(include_relations=True)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/active', methods=['GET'])
@jwt_required()
def get_active_reservation():
    """Get user's current active reservation"""
    try:
        user_id = get_jwt_identity()
        
        reservation = Reservation.query.filter_by(
            user_id=user_id,
            is_active=True
        ).first()
        
        if not reservation:
            return jsonify({'message': 'No active reservation'}), 200
        
        # Calculate current cost (without completing reservation)
        spot = reservation.parking_spot
        lot = spot.parking_lot
        current_cost = reservation.calculate_cost(lot.price_per_hour)
        
        result = reservation.to_dict(include_relations=True)
        result['current_cost'] = current_cost
        
        return jsonify({'reservation': result}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:reservation_id>', methods=['PUT'])
@jwt_required()
def update_reservation(reservation_id):
    """Update reservation details (vehicle number, remarks)"""
    try:
        user_id = get_jwt_identity()
        
        reservation = Reservation.query.filter_by(
            id=reservation_id,
            user_id=user_id,
            is_active=True
        ).first()
        
        if not reservation:
            return jsonify({'error': 'Active reservation not found'}), 404
        
        data = request.get_json()
        
        if 'vehicle_number' in data:
            reservation.vehicle_number = data['vehicle_number']
        
        if 'remarks' in data:
            reservation.remarks = data['remarks']
        
        db.session.commit()
        
        return jsonify({
            'message': 'Reservation updated successfully',
            'reservation': reservation.to_dict(include_relations=True)
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:reservation_id>/checkin', methods=['POST'])
@jwt_required()
def checkin_reservation(reservation_id):
    """Check-in / Confirm vehicle parking"""
    try:
        user_id = get_jwt_identity()
        
        reservation = Reservation.query.filter_by(
            id=reservation_id,
            user_id=user_id,
            is_active=True
        ).first()
        
        if not reservation:
            return jsonify({'error': 'Active reservation not found'}), 404
        
        # Update parking timestamp to current time if needed
        # Already set during reservation creation, but can be updated
        
        return jsonify({
            'message': 'Vehicle checked-in successfully',
            'reservation': reservation.to_dict(include_relations=True)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:reservation_id>/release', methods=['POST'])
@jwt_required()
def release_reservation(reservation_id):
    """Release/checkout from parking spot"""
    try:
        user_id = get_jwt_identity()
        
        reservation = Reservation.query.filter_by(
            id=reservation_id,
            user_id=user_id,
            is_active=True
        ).first()
        
        if not reservation:
            return jsonify({'error': 'Active reservation not found'}), 404
        
        # Get parking spot and lot details
        spot = reservation.parking_spot
        lot = spot.parking_lot
        
        # Calculate cost
        reservation.calculate_cost(lot.price_per_hour)
        
        # Complete reservation
        reservation.complete_reservation()
        
        # Mark spot as available
        spot.mark_available()
        
        db.session.commit()
        
        return jsonify({
            'message': 'Parking spot released successfully',
            'reservation': reservation.to_dict(include_relations=True),
            'cost': reservation.parking_cost
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:reservation_id>/cancel', methods=['POST'])
@jwt_required()
def cancel_reservation(reservation_id):
    """Cancel an active reservation"""
    try:
        user_id = get_jwt_identity()
        
        reservation = Reservation.query.filter_by(
            id=reservation_id,
            user_id=user_id,
            is_active=True
        ).first()
        
        if not reservation:
            return jsonify({'error': 'Active reservation not found'}), 404
        
        # Get parking spot
        spot = reservation.parking_spot
        
        # Mark reservation as inactive (cancelled)
        reservation.is_active = False
        reservation.leaving_timestamp = datetime.utcnow()
        reservation.remarks = (reservation.remarks or '') + ' [CANCELLED]'
        
        # Mark spot as available
        spot.mark_available()
        
        db.session.commit()
        
        return jsonify({
            'message': 'Reservation cancelled successfully',
            'reservation': reservation.to_dict(include_relations=True)
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/history', methods=['GET'])
@jwt_required()
def get_reservation_history():
    """Get reservation history with filters"""
    try:
        user_id = get_jwt_identity()
        
        # Filters
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        lot_id = request.args.get('lot_id', type=int)
        
        query = Reservation.query.filter_by(user_id=user_id)
        
        if start_date:
            try:
                start = datetime.fromisoformat(start_date)
                query = query.filter(Reservation.parking_timestamp >= start)
            except ValueError:
                return jsonify({'error': 'Invalid start_date format'}), 400
        
        if end_date:
            try:
                end = datetime.fromisoformat(end_date)
                query = query.filter(Reservation.parking_timestamp <= end)
            except ValueError:
                return jsonify({'error': 'Invalid end_date format'}), 400
        
        if lot_id:
            query = query.join(ParkingSpot).filter(ParkingSpot.lot_id == lot_id)
        
        reservations = query.order_by(Reservation.parking_timestamp.desc()).all()
        
        return jsonify({
            'reservations': [r.to_dict(include_relations=True) for r in reservations],
            'count': len(reservations)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500