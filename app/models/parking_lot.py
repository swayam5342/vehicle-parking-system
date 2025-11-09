from app import db
from datetime import datetime

class ParkingLot(db.Model):
    __tablename__ = 'parking_lots'
    __allow_unmapped__ = True
    id = db.Column(db.Integer, primary_key=True)
    prime_location_name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    address = db.Column(db.String(200), nullable=False)
    pincode = db.Column(db.String(10), nullable=False)
    number_of_spots = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    spots = db.relationship('ParkingSpot', backref='lot', lazy=True, cascade='all, delete-orphan')

    def to_dict(self, include_spots=False):
        available_spots = sum(1 for spot in self.spots if spot.status == 'A') #type:ignore
        result = {
            'id': self.id,
            'prime_location_name': self.prime_location_name,
            'price': self.price,
            'address': self.address,
            'pincode': self.pincode,
            'number_of_spots': self.number_of_spots,
            'available_spots': available_spots,
            'occupied_spots': self.number_of_spots - available_spots,
            'created_at': self.created_at.isoformat()
        }
        if include_spots:
            result['spots'] = [spot.to_dict() for spot in self.spots] #type:ignore
        return result