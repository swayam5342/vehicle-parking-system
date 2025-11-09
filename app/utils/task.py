from celery import Celery
from celery.schedules import crontab
from datetime import datetime, timedelta
from flask import current_app
import csv
import io
import requests

# Initialize Celery
celery = Celery('parking_app')

def init_celery(app):
    """Initialize Celery with Flask app context"""
    celery.conf.update(
        broker_url=app.config['CELERY_BROKER_URL'],
        result_backend=app.config['CELERY_RESULT_BACKEND'],
        timezone='UTC',
        enable_utc=True,
    )
    
    # Configure periodic tasks
    celery.conf.beat_schedule = {
        'daily-reminders': {
            'task': 'app.tasks.send_daily_reminders',
            'schedule': crontab(hour=18, minute=0),  # 6 PM daily
        },
        'monthly-reports': {
            'task': 'app.tasks.send_monthly_reports',
            'schedule': crontab(day_of_month=1, hour=9, minute=0),  # 1st of month at 9 AM
        },
    }
    
    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
    
    celery.Task = ContextTask
    return celery

# ==================== Daily Reminders ====================

@celery.task
def send_daily_reminders():
    """Send daily reminders to inactive users"""
    from app.models.user import User
    from app.models.reservation import Reservation
    from app.models.parking_lot import ParkingLot
    
    try:
        # Get users who haven't parked in last 7 days
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        
        # Get all users
        all_users = User.query.filter_by(role='user', is_active=True).all()
        
        for user in all_users:
            # Check last reservation
            last_reservation = Reservation.query.filter_by(
                user_id=user.id
            ).order_by(Reservation.parking_timestamp.desc()).first()
            
            if not last_reservation or last_reservation.parking_timestamp < seven_days_ago:
                # Send reminder
                send_reminder_notification(user)
        
        # Check if new parking lots were created
        new_lots = ParkingLot.query.filter(
            ParkingLot.created_at >= datetime.utcnow() - timedelta(days=1)
        ).all()
        
        if new_lots:
            for user in all_users:
                send_new_lot_notification(user, new_lots)
        
        return {'status': 'success', 'message': 'Daily reminders sent'}
        
    except Exception as e:
        return {'status': 'error', 'message': str(e)}

def send_reminder_notification(user):
    """Send reminder via Google Chat or Email"""
    try:
        webhook_url = current_app.config.get('GOOGLE_CHAT_WEBHOOK')
        
        if webhook_url:
            message = {
                'text': f'Hi {user.username}! We noticed you haven\'t used our parking service recently. Book a spot today!'
            }
            requests.post(webhook_url, json=message)
        else:
            # Fallback to email (implement email sending)
            print(f"Reminder email would be sent to {user.email}")
        
    except Exception as e:
        print(f"Error sending reminder to {user.username}: {str(e)}")

def send_new_lot_notification(user, new_lots):
    """Notify users about new parking lots"""
    try:
        webhook_url = current_app.config.get('GOOGLE_CHAT_WEBHOOK')
        
        if webhook_url:
            lot_names = ', '.join([lot.prime_location_name for lot in new_lots])
            message = {
                'text': f'Hi {user.username}! New parking lots are now available: {lot_names}. Check them out!'
            }
            requests.post(webhook_url, json=message)
        
    except Exception as e:
        print(f"Error sending new lot notification to {user.username}: {str(e)}")

# ==================== Monthly Reports ====================

@celery.task
def send_monthly_reports():
    """Send monthly activity reports to all users"""
    from app.models.user import User
    
    try:
        users = User.query.filter_by(role='user', is_active=True).all()
        
        for user in users:
            generate_and_send_monthly_report.delay(user.id)
        
        return {'status': 'success', 'message': 'Monthly report jobs queued'}
        
    except Exception as e:
        return {'status': 'error', 'message': str(e)}

@celery.task
def generate_and_send_monthly_report(user_id):
    """Generate and send monthly report for a specific user"""
    from app.models.user import User
    from app.models.reservation import Reservation
    from app.models.parking_lot import ParkingLot
    from sqlalchemy import func
    
    try:
        user = User.query.get(user_id)
        if not user:
            return {'status': 'error', 'message': 'User not found'}
        
        # Get last month's data
        today = datetime.utcnow()
        if today.month == 1:
            last_month = 12
            last_year = today.year - 1
        else:
            last_month = today.month - 1
            last_year = today.year
        
        start_date = datetime(last_year, last_month, 1)
        if last_month == 12:
            end_date = datetime(last_year + 1, 1, 1)
        else:
            end_date = datetime(last_year, last_month + 1, 1)
        
        # Get reservations
        reservations = Reservation.query.filter(
            Reservation.user_id == user_id,
            Reservation.parking_timestamp >= start_date,
            Reservation.parking_timestamp < end_date
        ).all()
        
        # Calculate statistics
        total_bookings = len(reservations)
        total_spent = sum(r.parking_cost for r in reservations)
        total_hours = sum(r.get_duration_hours() for r in reservations)
        
        # Most used lot
        lot_usage = {}
        for r in reservations:
            lot_name = r.parking_spot.parking_lot.prime_location_name
            lot_usage[lot_name] = lot_usage.get(lot_name, 0) + 1
        
        most_used_lot = max(lot_usage.items(), key=lambda x: x[1])[0] if lot_usage else 'N/A'
        
        # Generate HTML report
        html_content = generate_html_report(
            user, last_month, last_year, total_bookings, 
            total_spent, total_hours, most_used_lot, lot_usage
        )
        
        # Send email (implement actual email sending)
        print(f"Monthly report would be sent to {user.email}")
        print(f"Total bookings: {total_bookings}, Total spent: ${total_spent}")
        
        return {'status': 'success', 'user': user.username}
        
    except Exception as e:
        return {'status': 'error', 'message': str(e)}

def generate_html_report(user, month, year, bookings, spent, hours, most_used, lot_usage):
    """Generate HTML report"""
    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                   'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .header {{ background-color: #4CAF50; color: white; padding: 20px; }}
            .content {{ padding: 20px; }}
            .stat {{ margin: 10px 0; }}
            .stat-label {{ font-weight: bold; }}
            table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
            th {{ background-color: #4CAF50; color: white; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>Monthly Parking Report</h1>
            <p>{month_names[month-1]} {year}</p>
        </div>
        <div class="content">
            <h2>Hi {user.username}!</h2>
            <p>Here's your parking activity summary for last month:</p>
            
            <div class="stat">
                <span class="stat-label">Total Bookings:</span> {bookings}
            </div>
            <div class="stat">
                <span class="stat-label">Total Amount Spent:</span> ${spent:.2f}
            </div>
            <div class="stat">
                <span class="stat-label">Total Parking Hours:</span> {hours:.2f} hours
            </div>
            <div class="stat">
                <span class="stat-label">Most Used Parking Lot:</span> {most_used}
            </div>
            
            <h3>Parking Lot Usage</h3>
            <table>
                <tr>
                    <th>Parking Lot</th>
                    <th>Times Used</th>
                </tr>
    """
    
    for lot_name, count in lot_usage.items():
        html += f"""
                <tr>
                    <td>{lot_name}</td>
                    <td>{count}</td>
                </tr>
        """
    
    html += """
            </table>
            
            <p style="margin-top: 30px;">Thank you for using our parking service!</p>
        </div>
    </body>
    </html>
    """
    
    return html

# ==================== CSV Export ====================

@celery.task
def export_user_reservations_csv(user_id):
    """Export user's reservation history to CSV"""
    from app.models.reservation import Reservation
    from app import redis_client
    
    try:
        reservations = Reservation.query.filter_by(user_id=user_id).order_by(
            Reservation.parking_timestamp.desc()
        ).all()
        
        # Generate CSV
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Headers
        writer.writerow([
            'Reservation ID', 'Spot Number', 'Lot Name', 
            'Parking Time', 'Leaving Time', 'Duration (hours)', 
            'Cost', 'Vehicle Number', 'Status'
        ])
        
        # Data
        for r in reservations:
            writer.writerow([
                r.id,
                r.parking_spot.spot_number,
                r.parking_spot.parking_lot.prime_location_name,
                r.parking_timestamp.strftime('%Y-%m-%d %H:%M'),
                r.leaving_timestamp.strftime('%Y-%m-%d %H:%M') if r.leaving_timestamp else 'Active',
                f"{r.get_duration_hours():.2f}",
                f"${r.parking_cost:.2f}",
                r.vehicle_number or 'N/A',
                'Active' if r.is_active else 'Completed'
            ])
        
        csv_content = output.getvalue()
        
        # Store in Redis with expiry (1 hour)
        cache_key = f"csv_export:{user_id}"
        redis_client.setex(cache_key, 3600, csv_content)
        
        return {'status': 'success', 'cache_key': cache_key}
        
    except Exception as e:
        return {'status': 'error', 'message': str(e)}