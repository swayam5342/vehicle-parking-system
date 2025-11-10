from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_redis import FlaskRedis
from celery import Celery
from app.config import DevelopmentConfig
from flask_cors import CORS

db = SQLAlchemy()
jwt = JWTManager()
redis_client = FlaskRedis()
celery_app = Celery(__name__)

blacklist = set()
@jwt.token_in_blocklist_loader
def check_if_token_revoked(jwt_header, jwt_payload):
    return jwt_payload["jti"] in blacklist

def create_app(config_class=DevelopmentConfig):
    
    app = Flask(__name__)
    app.config.from_object(config_class)
    CORS(app, resources={r"/*": {"origins": r"/*"}})

    db.init_app(app)
    jwt.init_app(app)
    redis_client.init_app(app)

    from app.models.reservation import Reservation #type:ignore
    from app.models.user import User #type:ignore
    from app.models.parking_lot import ParkingLot #type:ignore
    from app.models.parking_spot import ParkingSpot #type:ignore


    with app.app_context():
        db.create_all()
        create_admin_user()

    from app.routes.auth import auth_bp
    from app.routes.profile import profile_bp
    from app.routes.user import user_bp
    from app.routes.lot import bp as lot_bp
    from app.routes.spot import bp as spot_bp
    from app.routes.reservation import bp as reservation_bp
    app.register_blueprint(user_bp, url_prefix='/user')
    app.register_blueprint(profile_bp, url_prefix='/api')
    app.register_blueprint(auth_bp)
    app.register_blueprint(lot_bp, url_prefix='/api/parking')
    app.register_blueprint(spot_bp)
    app.register_blueprint(reservation_bp, url_prefix='/api/reservations')

    return app


def create_admin_user():
    from app.models.user import User
    
    admin = User.query.filter_by(role='admin').first()
    if not admin:
        admin = User(
            username='admin', #type:ignore
            email='admin@parking.com',#type:ignore
            role='admin'#type:ignore
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print("✓ Admin user created - username: admin, password: admin123")


def make_celery(app=None):
    app = app or create_app()
    celery_app.conf.update(app.config)
    class ContextTask(celery_app.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return super().__call__(*args, **kwargs)
    celery_app.Task = ContextTask
    return celery_app
