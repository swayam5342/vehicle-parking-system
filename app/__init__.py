from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_redis import FlaskRedis
from celery import Celery
from celery.schedules import crontab
from flask_mail import Mail
from flask_caching import Cache
from app.config import DevelopmentConfig
from flask_cors import CORS
from dotenv import load_dotenv
import os
load_dotenv()

db = SQLAlchemy()
mail = Mail()
jwt = JWTManager()
cache = Cache()
redis_client = FlaskRedis()
celery_app = Celery(__name__)
blacklist = set()

def create_app(config_class=DevelopmentConfig):
    app = Flask(__name__)
    app.config.from_object(config_class)

    CORS(app, resources={r"/*": {"origins": "*"}}, supports_credentials=True)

    db.init_app(app)
    jwt.init_app(app)
    redis_client.init_app(app)
    cache.init_app(app)
    mail.init_app(app)
    celery = init_celery(app)

    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        return jwt_payload["jti"] in blacklist

    from app.models.reservation import Reservation
    from app.models.user import User
    from app.models.parking_lot import ParkingLot
    from app.models.parking_spot import ParkingSpot

    with app.app_context():
        db.create_all()
        create_admin_user()

    from app.routes.auth import auth_bp
    from app.routes.profile import profile_bp
    from app.routes.user import user_bp
    from app.routes.lot import bp as lot_bp
    from app.routes.spot import bp as spot_bp
    from app.routes.reservation import bp as reservation_bp
    from app.routes.export import bp as export_bp
    

    app.register_blueprint(user_bp, url_prefix='/api/user')
    app.register_blueprint(profile_bp, url_prefix='/api')
    app.register_blueprint(auth_bp, url_prefix='/api')
    app.register_blueprint(lot_bp, url_prefix='/api')
    app.register_blueprint(spot_bp, url_prefix='/api/spots')
    app.register_blueprint(reservation_bp, url_prefix='/api/reservations')
    app.register_blueprint(export_bp, url_prefix='/api')

    return app,celery


def create_admin_user():
    from app.models.user import User
    admin = User.query.filter_by(role='admin').first()
    test_admin ={"username":'admin',
            "email":'admin@parking.com',
            "role":'admin'
        }
    if not admin:
        admin = User(**test_admin)
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print("✓ Admin user created - username: admin, password: admin123")


def init_celery(flask_app):
    celery_app.conf.update(
        broker_url=flask_app.config['CELERY_BROKER_URL'],
        result_backend=flask_app.config['CELERY_RESULT_BACKEND'],
        timezone='Asia/Kolkata',
        enable_utc=True,
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        task_track_started=True,
        task_time_limit=30 * 60,
        task_soft_time_limit=25 * 60,
    )

    # ✅ Correct task paths
    celery_app.conf.beat_schedule = {
        'monthly': {
            'task': 'app.utils.monthly.monthly_report',   # <-- correct path
            'schedule': crontab(minute=30,hour=9),            # every 5 minutes
            'options': {'expires': 3600}
        },
        'daily': {
            'task': 'app.utils.daily.daily_reminder',     # <-- correct path
            'schedule': crontab(minute='0', hour='12'),
            'options': {'expires': 3600}
        },
    }

    class ContextTask(celery_app.Task):
        """Run Celery tasks inside Flask app context"""
        def __call__(self, *args, **kwargs):
            with flask_app.app_context():
                return self.run(*args, **kwargs)

    celery_app.Task = ContextTask
    import app.utils.export
    import app.utils.monthly
    import app.utils.daily

    return celery_app
