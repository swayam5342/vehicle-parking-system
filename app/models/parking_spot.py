from app import db

class ParkingSpot(db.Model):
    __tablename__ = 'parking_spots'
    
    id = db.Column(db.Integer, primary_key=True)
    lot_id = db.Column(db.Integer, db.ForeignKey('parking_lots.id'), nullable=False, index=True)
    spot_number = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(1), default='A', nullable=False)  # 'A' = Available, 'O' = Occupied
    reservations = db.relationship('Reservation', back_populates='parking_spot', lazy='dynamic', cascade='all, delete-orphan')


    
    __table_args__ = (
        db.UniqueConstraint('lot_id', 'spot_number', name='unique_spot_per_lot'),
    )
    
    def is_available(self):
        return self.status == 'A'
    
    def mark_occupied(self):
        self.status = 'O'
    
    def mark_available(self):
        self.status = 'A'
    
    def get_current_reservation(self):
        return self.reservations.filter_by(leaving_timestamp=None).first()
    
    def to_dict(self, include_reservation=False):
        data = {
            'id': self.id,
            'lot_id': self.lot_id,
            'spot_number': self.spot_number,
            'status': self.status,
            'status_display': 'Available' if self.status == 'A' else 'Occupied'
        }
        
        if include_reservation:
            current_reservation = self.get_current_reservation()
            if current_reservation:
                data['current_reservation'] = current_reservation.to_dict()
        return data
    
    def __repr__(self):
        return f'<ParkingSpot {self.spot_number} - Lot {self.lot_id}>'
