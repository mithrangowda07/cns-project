"""Adaptive Cryptographic Algorithm Selection System - Flask Application."""

import os

from gevent import monkey

monkey.patch_all()

from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_socketio import SocketIO
from werkzeug.security import generate_password_hash

from config import Config
from models import db
from models.user import User
from routes.analytics_routes import analytics_bp
from routes.auth_routes import auth_bp
from routes.message_routes import message_bp
from routes.network_routes import network_bp
from services.socket_service import register_socket_handlers

socketio = SocketIO()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(os.path.join(os.path.dirname(__file__), "database"), exist_ok=True)

    CORS(app, origins=Config.CORS_ORIGINS, supports_credentials=True)
    db.init_app(app)
    JWTManager(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(message_bp)
    app.register_blueprint(network_bp)
    app.register_blueprint(analytics_bp)

    socketio.init_app(
        app,
        async_mode="gevent",
        cors_allowed_origins="*",
        logger=True,
        engineio_logger=False,
    )
    register_socket_handlers(socketio)

    with app.app_context():
        db.create_all()
        _seed_users()

    return app


def _seed_users():
    """Create fixed demo users if they do not exist."""
    users = [
        ("device1", "password1"),
        ("device2", "password2"),
    ]
    for username, password in users:
        if not User.query.filter_by(username=username).first():
            user = User(
                username=username,
                password_hash=generate_password_hash(password),
            )
            db.session.add(user)
    db.session.commit()


app = create_app()

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000, debug=True, use_reloader=False)
