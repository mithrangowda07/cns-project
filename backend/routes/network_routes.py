from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from models import db
from models.network_log import NetworkLog
from services.decision_engine import decision_engine
from services.qos_service import qos_service
from services.socket_service import get_switch_history

network_bp = Blueprint("network", __name__, url_prefix="/api/network")


@network_bp.route("/current", methods=["GET"])
@jwt_required()
def current_network():
    state = qos_service.get_state()
    decision = decision_engine.select_algorithm()
    return jsonify({
        **state,
        "network_score": decision["network_score"],
        "algorithm": decision["algorithm"],
        "selection_reason": decision["selection_reason"],
    })


@network_bp.route("/update", methods=["POST"])
@jwt_required()
def update_network():
    data = request.get_json() or {}
    preset = data.get("preset")

    if preset:
        try:
            qos_service.apply_preset(preset)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
    else:
        qos_service.update(
            latency=data.get("latency"),
            bandwidth=data.get("bandwidth"),
            packet_loss=data.get("packet_loss"),
        )

    state = qos_service.get_state()
    decision = decision_engine.select_algorithm()

    log = NetworkLog(
        latency=state["latency"],
        bandwidth=state["bandwidth"],
        packet_loss=state["packet_loss"],
        network_score=decision["network_score"],
        selected_algorithm=decision["algorithm"],
        selection_reason=decision["selection_reason"],
    )
    db.session.add(log)
    db.session.commit()

    response = {
        **state,
        "network_score": decision["network_score"],
        "algorithm": decision["algorithm"],
        "selection_reason": decision["selection_reason"],
    }

    try:
        from app import socketio
        from services.socket_service import broadcast_network_state

        broadcast_network_state(socketio)
    except Exception:
        pass

    return jsonify(response)


@network_bp.route("/logs", methods=["GET"])
@jwt_required()
def network_logs():
    logs = NetworkLog.query.order_by(NetworkLog.timestamp.desc()).limit(100).all()
    return jsonify({
        "logs": [l.to_dict() for l in logs],
        "switch_history": get_switch_history(),
    })
