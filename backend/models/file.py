from datetime import datetime, timezone

from models import db


class FileRecord(db.Model):
    __tablename__ = "files"

    id = db.Column(db.Integer, primary_key=True)
    sender = db.Column(db.String(80), nullable=False)
    receiver = db.Column(db.String(80), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    filepath = db.Column(db.String(512), nullable=False)
    algorithm_used = db.Column(db.String(32), nullable=False)
    encryption_time = db.Column(db.Float, nullable=False, default=0.0)
    decryption_time = db.Column(db.Float, nullable=False, default=0.0)
    file_size = db.Column(db.Integer, nullable=False, default=0)
    transfer_speed = db.Column(db.Float, nullable=True)
    latency = db.Column(db.Float, nullable=False, default=0.0)
    bandwidth = db.Column(db.Float, nullable=False, default=0.0)
    packet_loss = db.Column(db.Float, nullable=False, default=0.0)
    network_score = db.Column(db.Float, nullable=False, default=0.0)
    selection_reason = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "sender": self.sender,
            "receiver": self.receiver,
            "filename": self.filename,
            "filepath": self.filepath,
            "algorithm_used": self.algorithm_used,
            "encryption_time": self.encryption_time,
            "decryption_time": self.decryption_time,
            "file_size": self.file_size,
            "transfer_speed": self.transfer_speed,
            "latency": self.latency,
            "bandwidth": self.bandwidth,
            "packet_loss": self.packet_loss,
            "network_score": self.network_score,
            "selection_reason": self.selection_reason,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }
