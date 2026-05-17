"""Flask-SocketIO event handlers for real-time communication."""

import base64
import logging
import os
import time
from datetime import datetime, timezone

from flask import current_app, request
from flask_jwt_extended import decode_token
from flask_socketio import emit, join_room, leave_room

from models import db
from models.file import FileRecord
from models.message import Message
from models.network_log import NetworkLog
from services.decision_engine import decision_engine
from services.encryption_service import encryption_service
from services.qos_service import qos_service
from utils.helpers import get_peer

logger = logging.getLogger(__name__)

# sid -> username (request attrs do not persist across socket events)
_connected_users = {}
_user_algorithms = {}
_switch_history = []


def _get_username():
    return _connected_users.get(request.sid)


def register_socket_handlers(socketio):
    @socketio.on("connect")
    def on_connect(auth=None):
        token = _extract_token(auth)
        if not token:
            logger.warning("Socket connect rejected: no token")
            return False

        try:
            decoded = decode_token(token)
            username = decoded.get("sub")
            if username not in ("device1", "device2"):
                logger.warning("Socket connect rejected: invalid user %s", username)
                return False

            _connected_users[request.sid] = username
            join_room(username)
            join_room("broadcast")

            if username not in _user_algorithms:
                decision = decision_engine.select_algorithm()
                _user_algorithms[username] = decision["algorithm"]

            emit("connected", {"username": username, "peer": get_peer(username)})
            _emit_network_state(socketio)
            logger.info("Socket connected: %s (sid=%s)", username, request.sid)
        except Exception as exc:
            logger.exception("Socket connect failed: %s", exc)
            return False

    @socketio.on("disconnect")
    def on_disconnect():
        username = _connected_users.pop(request.sid, None)
        if username:
            leave_room(username)
            leave_room("broadcast")
            logger.info("Socket disconnected: %s", username)

    @socketio.on("update_network")
    def on_update_network(data):
        username = _get_username()
        if not username:
            emit("error", {"message": "Not authenticated"})
            return

        data = data or {}
        preset = data.get("preset")

        if preset:
            qos_service.apply_preset(preset)
        else:
            qos_service.update(
                latency=data.get("latency"),
                bandwidth=data.get("bandwidth"),
                packet_loss=data.get("packet_loss"),
            )

        _handle_algorithm_switch(socketio, username)
        _emit_network_state(socketio)

    @socketio.on("request_network_state")
    def on_request_network_state():
        if not _get_username():
            return
        _emit_network_state(socketio)

    @socketio.on("send_message")
    def on_send_message(data):
        username = _get_username()
        if not username:
            emit("error", {"message": "Not authenticated"})
            return

        data = data or {}
        text = data.get("message", "").strip()
        if not text:
            return

        peer = get_peer(username)
        if not peer:
            emit("error", {"message": "Invalid peer"})
            return

        try:
            payload = _process_text_message(username, peer, text)
        except Exception as exc:
            logger.exception("send_message failed: %s", exc)
            emit("error", {"message": str(exc)})
            return

        emit("message_status", {"id": payload["id"], "status": "encrypted"}, room=username)
        emit("message_status", {"id": payload["id"], "status": "sent"}, room=username)
        emit("new_message", payload, room=username)
        emit("message_status", {"id": payload["id"], "status": "delivered"}, room=peer)
        emit("new_message", payload, room=peer)
        emit("message_status", {"id": payload["id"], "status": "decrypted"}, room=peer)
        socketio.emit("metrics_update", _build_metrics(), room="broadcast")

    @socketio.on("send_file")
    def on_send_file(data):
        username = _get_username()
        if not username:
            emit("error", {"message": "Not authenticated"})
            return

        data = data or {}
        peer = get_peer(username)
        filename = data.get("filename", "file")
        file_b64 = data.get("content", "")
        file_size = data.get("file_size", 0)

        try:
            file_bytes = base64.b64decode(file_b64)
        except Exception:
            emit("error", {"message": "Invalid file data"})
            return

        try:
            payload = _process_file_message(username, peer, filename, file_bytes, file_size)
        except Exception as exc:
            logger.exception("send_file failed: %s", exc)
            emit("error", {"message": str(exc)})
            return

        emit("new_message", payload, room=username)
        emit("new_message", payload, room=peer)
        socketio.emit("metrics_update", _build_metrics(), room="broadcast")


def _extract_token(auth):
    if auth and isinstance(auth, dict):
        token = auth.get("token")
        if token:
            return token
    token = request.args.get("token")
    if token:
        return token
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:]
    return None


def _process_text_message(username, peer, text):
    state = qos_service.get_state()
    decision = decision_engine.select_algorithm()
    algorithm = decision["algorithm"]

    plaintext = text.encode("utf-8")
    encrypted_payload, enc_time = encryption_service.encrypt(plaintext, algorithm)

    transfer_delay = qos_service.simulate_transfer_delay_ms()
    time.sleep(transfer_delay / 1000.0)

    decrypted, dec_time = encryption_service.decrypt(encrypted_payload, algorithm)
    plain_text = decrypted.decode("utf-8")

    total_ms = enc_time + transfer_delay + dec_time
    transfer_speed = qos_service.compute_transfer_speed_kbps(len(plaintext), total_ms)

    msg = Message(
        sender=username,
        receiver=peer,
        message=plain_text,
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

    return {
        "id": msg.id,
        "sender": username,
        "receiver": peer,
        "message": plain_text,
        "algorithm_used": algorithm,
        "encryption_time": enc_time,
        "decryption_time": dec_time,
        "transfer_speed": transfer_speed,
        "latency": state["latency"],
        "bandwidth": state["bandwidth"],
        "packet_loss": state["packet_loss"],
        "network_score": decision["network_score"],
        "selection_reason": decision["selection_reason"],
        "timestamp": msg.timestamp.isoformat(),
        "status": "decrypted",
        "type": "text",
    }


def _process_file_message(username, peer, filename, file_bytes, file_size):
    state = qos_service.get_state()
    decision = decision_engine.select_algorithm()
    algorithm = decision["algorithm"]

    encrypted_payload, enc_time = encryption_service.encrypt(file_bytes, algorithm)
    transfer_delay = qos_service.simulate_transfer_delay_ms()
    time.sleep(transfer_delay / 1000.0)
    decrypted, dec_time = encryption_service.decrypt(encrypted_payload, algorithm)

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
        file_size=file_size or len(file_bytes),
        transfer_speed=transfer_speed,
        latency=state["latency"],
        bandwidth=state["bandwidth"],
        packet_loss=state["packet_loss"],
        network_score=decision["network_score"],
        selection_reason=decision["selection_reason"],
    )
    db.session.add(record)
    db.session.commit()

    return {
        "id": record.id,
        "sender": username,
        "receiver": peer,
        "filename": filename,
        "filepath": safe_name,
        "file_size": record.file_size,
        "algorithm_used": algorithm,
        "encryption_time": enc_time,
        "decryption_time": dec_time,
        "transfer_speed": transfer_speed,
        "timestamp": record.timestamp.isoformat(),
        "status": "decrypted",
        "type": "file",
        "download_url": f"/api/messages/files/{record.id}",
    }


def _handle_algorithm_switch(socketio, username):
    decision = decision_engine.select_algorithm()
    new_algo = decision["algorithm"]
    prev = _user_algorithms.get(username, new_algo)

    if prev != new_algo:
        log = NetworkLog(
            username=username,
            latency=decision["latency"],
            bandwidth=decision["bandwidth"],
            packet_loss=decision["packet_loss"],
            network_score=decision["network_score"],
            selected_algorithm=new_algo,
            selection_reason=decision["selection_reason"],
            previous_algorithm=prev,
        )
        db.session.add(log)
        db.session.commit()

        entry = {
            "from": prev,
            "to": new_algo,
            "reason": decision["selection_reason"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "network_score": decision["network_score"],
        }
        _switch_history.append(entry)
        if len(_switch_history) > 100:
            _switch_history.pop(0)

        direction = "degraded" if decision["network_score"] >= 30 else "improved"
        socketio.emit(
            "algorithm_switch",
            {
                "previous": prev,
                "current": new_algo,
                "direction": direction,
                "message": f"Network {direction}. Switching {prev} → {new_algo}",
                "reason": decision["selection_reason"],
                "network_score": decision["network_score"],
            },
            room="broadcast",
        )

    _user_algorithms[username] = new_algo


def _emit_network_state(socketio):
    state = qos_service.get_state()
    decision = decision_engine.select_algorithm()

    payload = {
        **state,
        "network_score": decision["network_score"],
        "algorithm": decision["algorithm"],
        "selection_reason": decision["selection_reason"],
    }
    socketio.emit("network_update", payload, room="broadcast")


def broadcast_network_state(socketio):
    """Called from REST network route to push live updates."""
    _emit_network_state(socketio)


def broadcast_message(socketio, payload, sender, peer):
    """Push new message to both devices via WebSocket."""
    socketio.emit("new_message", payload, room=sender)
    socketio.emit("new_message", payload, room=peer)


def _build_metrics():
    state = qos_service.get_state()
    decision = decision_engine.select_algorithm()
    return {
        "latency": state["latency"],
        "bandwidth": state["bandwidth"],
        "packet_loss": state["packet_loss"],
        "network_score": decision["network_score"],
        "algorithm": decision["algorithm"],
        "selection_reason": decision["selection_reason"],
        "switch_history": list(_switch_history[-20:]),
    }


def get_switch_history():
    return list(_switch_history)
