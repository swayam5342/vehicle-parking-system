from flask import Blueprint, jsonify, Response
from flask_jwt_extended import jwt_required, get_jwt_identity
from typing import Literal
from app.models.reservation import Reservation
from app.models.parking_lot import ParkingLot
from app.models.parking_spot import ParkingSpot
from app import db
from sqlalchemy import func

user_bp = Blueprint('user', __name__)


@user_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def user_dashboard() -> tuple[Response, Literal[200]] | tuple[Response, Literal[500]]:
    """Get user dashboard with statistics"""
    try:
        user_id = get_jwt_identity()

        active_reservations = Reservation.query.filter_by(
            user_id=user_id,
            check_out=False
        ).all()
        
        recent_reservations = Reservation.query.filter_by(
            user_id=user_id
        ).order_by(Reservation.parking_timestamp.desc()).limit(5).all()
        
        return jsonify({
            'active_reservations': [r.to_dict(include_relations=True) for r in active_reservations],
            'recent_reservations': [r.to_dict(include_relations=True) for r in recent_reservations]
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500




@user_bp.route('/statistics', methods=['GET'])
@jwt_required()
def get_statistics():
    try:
        user_id = get_jwt_identity()
        total_reservations = Reservation.query.filter_by(user_id=user_id).count()
        completed_reservations = Reservation.query.filter_by(
            user_id=user_id, 
            check_out=True
        ).count()
        
        total_spent = db.session.query(
            func.sum(Reservation.parking_cost)
        ).filter_by(user_id=user_id).scalar() or 0
        
        #all_reservations = Reservation.query.filter_by(user_id=user_id).all()
        lot_usage = (
            db.session.query(
                ParkingLot.name,
                ParkingLot.id,
                func.count(Reservation.id).label('count'),
                func.sum(Reservation.parking_cost).label('spent')
            )
            .select_from(ParkingLot)
            .join(ParkingSpot, ParkingSpot.lot_id == ParkingLot.id)
            .join(Reservation, Reservation.spot_id == ParkingSpot.id)
            .filter(Reservation.user_id == user_id)
            .group_by(ParkingLot.id)
            .all()
        )
        
        lot_usage_data = [
            {
                'lot_name': name,
                'lot_id': lot_id,
                'visits': count,
                'total_spent': float(spent or 0)
            }
            for name, lot_id, count, spent in lot_usage
        ]
        
        return jsonify({
            'total_reservations': total_reservations,
            'completed_reservations': completed_reservations,
            'active_reservations': total_reservations - completed_reservations,
            'total_spent': round(total_spent, 2),
            # 'total_hours': round(total_hours, 2),
            'average_cost_per_visit': round(total_spent / total_reservations, 2) if total_reservations > 0 else 0,
            'lot_usage': lot_usage_data
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# @user_bp.route('/statistics/monthly', methods=['GET'])
# @jwt_required()
# def get_monthly_statistics():
#     try:
#         user_id = get_jwt_identity()
        
#         # Get month and year from query params or use current
#         month = request.args.get('month', type=int, default=datetime.utcnow().month)
#         year = request.args.get('year', type=int, default=datetime.utcnow().year)
        
#         # Start and end of the month
#         start_date = datetime(year, month, 1)
#         if month == 12:
#             end_date = datetime(year + 1, 1, 1)
#         else:
#             end_date = datetime(year, month + 1, 1)
        
#         # Query reservations for the month
#         reservations = Reservation.query.filter(
#             Reservation.user_id == user_id,
#             Reservation.parking_timestamp >= start_date,
#             Reservation.parking_timestamp < end_date
#         ).all()
        
#         # Calculate statistics
#         total_bookings = len(reservations)
#         total_spent = sum(r.parking_cost for r in reservations)
#         total_hours = sum(r.get_duration_hours() for r in reservations)
        
#         # Most used lot
#         lot_usage = {}
#         for r in reservations:
#             lot_name = r.parking_spot.parking_lot.name
#             lot_usage[lot_name] = lot_usage.get(lot_name, 0) + 1
        
#         most_used_lot = max(lot_usage.items(), key=lambda x: x[1])[0] if lot_usage else None
        
#         return jsonify({
#             'month': month,
#             'year': year,
#             'statistics': {
#                 'total_bookings': total_bookings,
#                 'total_spent': round(total_spent, 2),
#                 'total_hours': round(total_hours, 2),
#                 'most_used_lot': most_used_lot
#             },
#             'lot_usage': lot_usage
#         }), 200
        
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500

# @bp.route('/statistics/yearly', methods=['GET'])
# @jwt_required()
# def get_yearly_statistics():
#     try:
#         user_id = get_jwt_identity()
#         year = request.args.get('year', type=int, default=datetime.utcnow().year)
        
#         # Monthly breakdown
#         monthly_data = []
#         for month in range(1, 13):
#             start_date = datetime(year, month, 1)
#             if month == 12:
#                 end_date = datetime(year + 1, 1, 1)
#             else:
#                 end_date = datetime(year, month + 1, 1)
            
#             reservations = Reservation.query.filter(
#                 Reservation.user_id == user_id,
#                 Reservation.parking_timestamp >= start_date,
#                 Reservation.parking_timestamp < end_date
#             ).all()
            
#             monthly_spent = sum(r.parking_cost for r in reservations)
#             monthly_data.append({
#                 'month': month,
#                 'bookings': len(reservations),
#                 'spent': round(monthly_spent, 2)
#             })
        
#         return jsonify({
#             'year': year,
#             'monthly_breakdown': monthly_data
#         }), 200
        
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500

# # ==================== Data Export ====================

# @bp.route('/export-reservations', methods=['POST'])
# @jwt_required()
# def export_reservations():
#     try:
#         user_id = get_jwt_identity()
        
#         # This will be handled by Celery in the jobs section
#         from app.utils.task import export_user_reservations_csv
        
#         task = export_user_reservations_csv.delay(user_id)
        
#         return jsonify({
#             'message': 'Export job started',
#             'task_id': task.id
#         }), 202
        
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500

# @bp.route('/download-export/<task_id>', methods=['GET'])
# @jwt_required()
# def download_export(task_id):
#     try:
#         user_id = get_jwt_identity()
#         from app import redis_client
        
#         cache_key = f"csv_export:{user_id}"
#         csv_data = redis_client.get(cache_key)
        
#         if not csv_data:
#             return jsonify({'error': 'Export not found or expired'}), 404
        
#         return jsonify({
#             'csv_data': csv_data,
#             'filename': f'parking_history_{user_id}.csv'
#         }), 200
        
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500
        
        
