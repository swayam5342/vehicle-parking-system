from app import db
from datetime import datetime

class ParkingSpot(db.Model):
    __tablename__ = 'parking_spots'
    __allow_unmapped__ = True
    id = db.Column(db.Integer, primary_key=True)
    lot_id = db.Column(db.Integer, db.ForeignKey('parking_lots.id'), nullable=False)
    spot_number = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(1), default='A')  # 'A' - Available, 'O' - Occupied
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reservations = db.relationship('Reservation', backref='spot', lazy=True)


    def to_dict(self):
        current_reservation = None
        for res in self.reservations: #type: ignore
            if res.leaving_timestamp is None:
                current_reservation = res.to_dict(include_relations=False)
                break
        
        return {
            'id': self.id,
            'lot_id': self.lot_id,
            'spot_number': self.spot_number,
            'status': self.status,
            'created_at': self.created_at.isoformat(),
            'current_reservation': current_reservation
        }