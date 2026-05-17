from datetime import datetime, timezone

from models import db


class NetworkLog(db.Model):
    __tablename__ = "network_logs"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=True)
    latency = db.Column(db.Float, nullable=False)
    bandwidth = db.Column(db.Float, nullable=False)
    packet_loss = db.Column(db.Float, nullable=False)
    network_score = db.Column(db.Float, nullable=False, default=0.0)
    selected_algorithm = db.Column(db.String(32), nullable=False)
    selection_reason = db.Column(db.Text, nullable=True)
    previous_algorithm = db.Column(db.String(32), nullable=True)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "latency": self.latency,
            "bandwidth": self.bandwidth,
            "packet_loss": self.packet_loss,
            "network_score": self.network_score,
            "selected_algorithm": self.selected_algorithm,
            "selection_reason": self.selection_reason,
            "previous_algorithm": self.previous_algorithm,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }
