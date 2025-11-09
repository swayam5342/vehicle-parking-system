from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_redis import FlaskRedis
from celery import Celery
from app.config import Config
from flask_cors import CORS

db = SQLAlchemy()
jwt = JWTManager()
redis_client = FlaskRedis()
celery_app = Celery(__name__)


def create_app(config_class=Config):
    
    app = Flask(__name__)
    app.config.from_object(config_class)
    CORS(app, resources={r"/*": {"origins": r"/*"}})

    db.init_app(app)
    jwt.init_app(app)
    redis_client.init_app(app)

    from app.models.reservation import Reservation
    from app.models.user import User
    from app.models.parking_lot import ParkingLot
    from app.models.parking_spot import ParkingSpot


    with app.app_context():
        db.create_all()
    from app.routes.auth import auth_bp
    app.register_blueprint(auth_bp)

    return app

def make_celery(app=None):
    app = app or create_app()
    celery_app.conf.update(app.config)
    class ContextTask(celery_app.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return super().__call__(*args, **kwargs)
    celery_app.Task = ContextTask
    return celery_app
