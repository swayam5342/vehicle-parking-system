from datetime import datetime
from app import celery_app as app
from app.models.user import User
from app.models.reservation import Reservation
from app.utils.email import sender
from flask import render_template


@app.task
def monthly_report():
    now = datetime.utcnow()
    month_name = now.strftime("%B %Y")

    users = User.query.filter(User.role != 'admin').all()
    if not users:
        return "No users found to send reports."

    for user in users:
        # Fetch user's reservations for the current month
        reservations = Reservation.query.filter(
            Reservation.user_id == user.id,
            Reservation.parking_timestamp >= datetime(now.year, now.month, 1)
        ).all()

        total_reservations = len(reservations)
        total_cost = sum(r.parking_cost or r.calculate_cost() for r in reservations)

        # Find most visited lot
        if reservations:
            lot_counts = {}
            for r in reservations:
                lot_name = r.parking_spot.lot.name
                lot_counts[lot_name] = lot_counts.get(lot_name, 0) + 1
            most_visited_lot = max(lot_counts, key=lot_counts.get) #type: ignore
        else:
            most_visited_lot = "No visits this month"

        # Render HTML template for the report
        body = render_template(
            "report.html",
            user=user,
            report_month=month_name,
            most_visited_lot=most_visited_lot,
            total_reservation=total_reservations,
            monthly_cost=round(total_cost, 2),
        )

        # Send email
        try:
            sender(
                to_email=user.email,
                subject=f"Your {month_name} Parking Report",
                body=body,
                is_html=True
            )
            print(f"✓ Report sent to {user.email}")
        except Exception as e:
            print(f"✗ Failed to send report to {user.email}: {e}")

    return f"Monthly reports sent to {len(users)} users."
