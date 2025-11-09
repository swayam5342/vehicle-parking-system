from datetime import datetime
from app import db

class Reservation(db.Model):
    __tablename__ = 'reservations'
    __allow_unmapped__ = True
    id = db.Column(db.Integer, primary_key=True)
    spot_id = db.Column(db.Integer, db.ForeignKey('parking_spots.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    vehicle_number = db.Column(db.String(20), nullable=False)
    parking_timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    check_out  = db.Column(db.Boolean, default=False)
    leaving_timestamp = db.Column(db.DateTime, nullable=True)
    parking_cost = db.Column(db.Float, nullable=True)
    remarks = db.Column(db.String(200))

    def to_dict(self, include_relations=True):
        result = {
            'id': self.id,
            'spot_id': self.spot_id,
            'user_id': self.user_id,
            'vehicle_number': self.vehicle_number,
            'parking_timestamp': self.parking_timestamp.isoformat(),
            'leaving_timestamp': self.leaving_timestamp.isoformat() if self.leaving_timestamp else None,
            'parking_cost': self.parking_cost,
            'remarks': self.remarks
        }
        
        if include_relations:
            result['spot_number'] = self.spot_id.spot_number
            result['lot_name'] = self.spot_id.lot.prime_location_name
            result['lot_price'] = self.spot_id.lot.price
            result['username'] = self.user_id.username
        
        return result
