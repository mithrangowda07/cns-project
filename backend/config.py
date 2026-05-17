import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "cns-adaptive-crypto-secret-key-change-in-prod-32bytes!")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "your-32-byte-secret-key-for-jwt-authentication-1234567890ab")
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR, 'database', 'app.db')}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB
    JWT_ACCESS_TOKEN_EXPIRES = 86400  # 24 hours
    CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # Algorithm selection thresholds (network_score)
    SCORE_HIGH_THRESHOLD = 60.0   # poor network -> AES
    SCORE_MODERATE_THRESHOLD = 30.0  # moderate -> AES+RSA, below -> ECC

    # Preset network profiles
    NETWORK_PRESETS = {
        "good": {"latency": 25, "bandwidth": 100, "packet_loss": 0.5},
        "moderate": {"latency": 120, "bandwidth": 25, "packet_loss": 3.0},
        "poor": {"latency": 350, "bandwidth": 2, "packet_loss": 15.0},
    }
