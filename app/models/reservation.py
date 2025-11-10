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
    
    parking_spot = db.relationship('ParkingSpot', back_populates='reservations', lazy='joined')
    user = db.relationship('User', back_populates='reservations', lazy='joined')
    def calculate_cost(self):
        price = self.parking_spot.lot.price
        if not self.leaving_timestamp:
            duration = datetime.utcnow() - self.parking_timestamp
        else:
            duration = self.leaving_timestamp - self.parking_timestamp
        
        hours = duration.total_seconds() / 3600
        if hours < 1:
            hours = 1

        self.parking_cost = round(hours * price, 2)
        return self.parking_cost

    def complete_reservation(self):
        """Mark reservation as complete"""
        self.leaving_timestamp = datetime.utcnow()
        self.check_out = True


    def to_dict(self, include_relations=True):
        result = {
            'id': self.id,
            'spot_id': self.spot_id,
            'user_id': self.user_id,
            'vehicle_number': self.vehicle_number,
            'parking_timestamp': self.parking_timestamp.isoformat(),
            'leaving_timestamp': self.leaving_timestamp.isoformat() if self.leaving_timestamp else None,
            'parking_cost': self.parking_cost
        }
        
        if include_relations:
            result['spot_number'] = self.parking_spot.spot_number
            result['lot_name'] = self.parking_spot.lot.prime_location_name
            result['lot_price'] = self.parking_spot.lot.price
            result['username'] = self.user.username
        
        return result
