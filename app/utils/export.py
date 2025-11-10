import io
import csv
from app.models.parking_lot import ParkingLot
from app.models.parking_spot import ParkingSpot
from app.models.reservation import Reservation
from flask import render_template
from app.models.user import User
from app.utils.email import csv_sender
from app import celery_app as app

@app.task
def export_reservations_csv(user_id):
    user = User.query.get(user_id)
    if not user:
        return f"User {user_id} not found."
    
    output = io.StringIO()
    headers = [
        "reservation_id",
        "lot_id",
        "spot_id",
        "prime_location",
        "parking_cost",
        "parking_timestamp",
    ]
    csv_writer = csv.DictWriter(output, fieldnames=headers)
    csv_writer.writeheader()
    reservations = (
        Reservation.query
        .join(ParkingSpot, Reservation.spot_id == ParkingSpot.id)
        .join(ParkingLot, ParkingSpot.lot_id == ParkingLot.id)
        .filter(Reservation.user_id == user_id)
        .all()
    )

    for reservation in reservations:
        csv_writer.writerow({
            "reservation_id": reservation.id,
            "lot_id": reservation.parking_spot.lot.id,
            "spot_id": reservation.parking_spot.id,
            "prime_location": reservation.parking_spot.lot.address if hasattr(reservation.parking_spot.lot, 'address') else "",
            "parking_cost": reservation.parking_cost or reservation.calculate_cost(),
            "parking_timestamp": reservation.parking_timestamp.isoformat(),
        })

    csv_content = output.getvalue()
    output.close()

    subject = "Your Parking Reservations Export"
    body = render_template("export.html", username=user.username)

    csv_sender(
        to_email=user.email,
        subject=subject,
        body=body,
        csv_attachment=csv_content
    )

    return f"Export for user {user.username} sent to {user.email}."
