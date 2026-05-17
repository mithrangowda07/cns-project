import base64
import os
import time

from flask import Blueprint, current_app, jsonify, request, send_from_directory
from flask_jwt_extended import get_jwt_identity, jwt_required
from werkzeug.utils import secure_filename

from models import db
from models.file import FileRecord
from models.message import Message
from services.decision_engine import decision_engine
from services.encryption_service import encryption_service
from services.qos_service import qos_service
from utils.helpers import allowed_peer, get_peer

message_bp = Blueprint("messages", __name__, url_prefix="/api/messages")


@message_bp.route("/", methods=["GET"])
@jwt_required()
def fetch_messages():
    username = get_jwt_identity()
    peer = get_peer(username)
    if not peer:
        return jsonify({"error": "Invalid user"}), 400

    messages = (
        Message.query.filter(
            ((Message.sender == username) & (Message.receiver == peer))
            | ((Message.sender == peer) & (Message.receiver == username))
        )
        .order_by(Message.timestamp.asc())
        .all()
    )
    return jsonify({"messages": [m.to_dict() for m in messages]})


@message_bp.route("/send", methods=["POST"])
@jwt_required()
def send_message():
    username = get_jwt_identity()
    peer = get_peer(username)
    data = request.get_json() or {}
    text = (data.get("message") or "").strip()

    if not text or not peer:
        return jsonify({"error": "Invalid message or peer"}), 400

    state = qos_service.get_state()
    decision = decision_engine.select_algorithm()
    algorithm = decision["algorithm"]

    plaintext = text.encode("utf-8")
    encrypted_payload, enc_time = encryption_service.encrypt(plaintext, algorithm)
    decrypted, dec_time = encryption_service.decrypt(encrypted_payload, algorithm)

    transfer_delay = qos_service.simulate_transfer_delay_ms()
    total_ms = enc_time + transfer_delay + dec_time
    transfer_speed = qos_service.compute_transfer_speed_kbps(len(plaintext), total_ms)

    msg = Message(
        sender=username,
        receiver=peer,
        message=decrypted.decode("utf-8"),
        encrypted_message=str(encrypted_payload)[:2000],
        algorithm_used=algorithm,
        encryption_time=enc_time,
        decryption_time=dec_time,
        transfer_speed=transfer_speed,
        latency=state["latency"],
        bandwidth=state["bandwidth"],
        packet_loss=state["packet_loss"],
        network_score=decision["network_score"],
        selection_reason=decision["selection_reason"],
    )
    db.session.add(msg)
    db.session.commit()

    payload = {
        **msg.to_dict(),
        "status": "decrypted",
        "type": "text",
    }

    try:
        from app import socketio
        from services.socket_service import broadcast_message

        broadcast_message(socketio, payload, username, peer)
    except Exception:
        pass

    return jsonify({"message": msg.to_dict()}), 201


@message_bp.route("/upload", methods=["POST"])
@jwt_required()
def upload_file():
    username = get_jwt_identity()
    peer = get_peer(username)

    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "Empty filename"}), 400

    filename = secure_filename(file.filename)
    file_bytes = file.read()

    state = qos_service.get_state()
    decision = decision_engine.select_algorithm()
    algorithm = decision["algorithm"]

    encrypted_payload, enc_time = encryption_service.encrypt(file_bytes, algorithm)
    decrypted, dec_time = encryption_service.decrypt(encrypted_payload, algorithm)

    transfer_delay = qos_service.simulate_transfer_delay_ms()
    total_ms = enc_time + transfer_delay + dec_time
    transfer_speed = qos_service.compute_transfer_speed_kbps(len(file_bytes), total_ms)

    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    safe_name = f"{int(time.time())}_{filename}"
    filepath = os.path.join(upload_dir, safe_name)
    with open(filepath, "wb") as f:
        f.write(decrypted)

    record = FileRecord(
        sender=username,
        receiver=peer,
        filename=filename,
        filepath=safe_name,
        algorithm_used=algorithm,
        encryption_time=enc_time,
        decryption_time=dec_time,
        file_size=len(file_bytes),
        transfer_speed=transfer_speed,
        latency=state["latency"],
        bandwidth=state["bandwidth"],
        packet_loss=state["packet_loss"],
        network_score=decision["network_score"],
        selection_reason=decision["selection_reason"],
    )
    db.session.add(record)
    db.session.commit()

    result = record.to_dict()
    result["download_url"] = f"/api/messages/files/{record.id}"
    return jsonify({"file": result}), 201


@message_bp.route("/files", methods=["GET"])
@jwt_required()
def list_files():
    username = get_jwt_identity()
    peer = get_peer(username)
    files = (
        FileRecord.query.filter(
            ((FileRecord.sender == username) & (FileRecord.receiver == peer))
            | ((FileRecord.sender == peer) & (FileRecord.receiver == username))
        )
        .order_by(FileRecord.timestamp.desc())
        .all()
    )
    return jsonify({"files": [f.to_dict() for f in files]})


@message_bp.route("/files/<int:file_id>", methods=["GET"])
@jwt_required()
def download_file(file_id):
    username = get_jwt_identity()
    record = FileRecord.query.get_or_404(file_id)
    if username not in (record.sender, record.receiver):
        return jsonify({"error": "Forbidden"}), 403

    upload_dir = current_app.config["UPLOAD_FOLDER"]
    return send_from_directory(upload_dir, record.filepath, as_attachment=True, download_name=record.filename)
