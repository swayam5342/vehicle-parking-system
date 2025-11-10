from datetime import datetime, timedelta
from flask import render_template, current_app
from app import celery_app as app
from app.models.user import User
from app.models.parking_lot import ParkingLot as Lot
from app.utils.email import sender 


@app.task
def daily_reminder():
    """Send daily reminder about new parking lots added nearby in the last 24 hours."""
    try:
        # Determine last 24 hours based on IST
        time_threshold = datetime.now() - timedelta(hours=24)

        # Fetch lots created in that window
        new_lots = Lot.query.filter(Lot.created_at >= time_threshold).all()
        if not new_lots:
            print("No new parking lots in the last 24 hours.")
            return "No new lots found."

        for lot in new_lots:
            users = User.query.filter_by(pincode=lot.pincode).all()
            if not users:
                continue

            for user in users:
                subject = "New Parking Lot Available in Your Area"
                body = render_template(
                    "reminder.html",
                    user=user,
                    lot=lot,
                    url=f"{current_app.config.get('FRONTEND_URL', '#')}/dashboard/available_lots"
                )

                try:
                    sender(
                        to_email=user.email,
                        subject=subject,
                        body=body,
                        is_html=True
                    )
                    print(f"✓ Sent daily reminder to {user.email}")
                except Exception as e:
                    print(f"✗ Failed to send reminder to {user.email}: {e}")

        return "Daily reminders sent."
    except Exception as e:
        print(f"Error in daily_reminder: {e}")
        return str(e)
