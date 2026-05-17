from collections import Counter
from datetime import datetime

from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
from sqlalchemy import func

from models import db
from models.file import FileRecord
from models.message import Message
from models.network_log import NetworkLog

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@analytics_bp.route("/summary", methods=["GET"])
@jwt_required()
def summary():
    total_messages = Message.query.count()
    total_files = FileRecord.query.count()

    algo_counts = db.session.query(
        Message.algorithm_used, func.count(Message.id)
    ).group_by(Message.algorithm_used).all()

    file_algos = db.session.query(
        FileRecord.algorithm_used, func.count(FileRecord.id)
    ).group_by(FileRecord.algorithm_used).all()

    combined = Counter()
    for algo, count in algo_counts:
        combined[algo] += count
    for algo, count in file_algos:
        combined[algo] += count

    most_used = combined.most_common(1)[0][0] if combined else "N/A"

    avg_latency = db.session.query(func.avg(Message.latency)).scalar() or 0
    avg_enc_time = db.session.query(func.avg(Message.encryption_time)).scalar() or 0

    return jsonify({
        "total_messages": total_messages,
        "total_files": total_files,
        "most_used_algorithm": most_used,
        "average_latency": round(float(avg_latency), 2),
        "average_encryption_time": round(float(avg_enc_time), 3),
    })


@analytics_bp.route("/graphs", methods=["GET"])
@jwt_required()
def graphs_data():
    network_logs = NetworkLog.query.order_by(NetworkLog.timestamp.asc()).all()
    messages = Message.query.order_by(Message.timestamp.asc()).all()
    files = FileRecord.query.order_by(FileRecord.timestamp.asc()).all()

    bandwidth_over_time = [
        {"timestamp": l.timestamp.isoformat(), "bandwidth": l.bandwidth}
        for l in network_logs
    ]
    if not bandwidth_over_time:
        bandwidth_over_time = [
            {"timestamp": m.timestamp.isoformat(), "bandwidth": m.bandwidth}
            for m in messages[-50:]
        ]

    latency_over_time = [
        {"timestamp": l.timestamp.isoformat(), "latency": l.latency}
        for l in network_logs
    ]
    if not latency_over_time:
        latency_over_time = [
            {"timestamp": m.timestamp.isoformat(), "latency": m.latency}
            for m in messages[-50:]
        ]

    algorithm_timeline = []
    for log in network_logs:
        if log.previous_algorithm and log.previous_algorithm != log.selected_algorithm:
            algorithm_timeline.append({
                "timestamp": log.timestamp.isoformat(),
                "from": log.previous_algorithm,
                "to": log.selected_algorithm,
                "algorithm": log.selected_algorithm,
            })
    for m in messages:
        algorithm_timeline.append({
            "timestamp": m.timestamp.isoformat(),
            "algorithm": m.algorithm_used,
            "from": None,
            "to": m.algorithm_used,
        })
    algorithm_timeline.sort(key=lambda x: x["timestamp"])

    enc_by_algo = {}
    for m in messages:
        algo = m.algorithm_used
        if algo not in enc_by_algo:
            enc_by_algo[algo] = {"encryption_times": [], "decryption_times": []}
        enc_by_algo[algo]["encryption_times"].append(m.encryption_time)
        enc_by_algo[algo]["decryption_times"].append(m.decryption_time)

    encryption_comparison = []
    for algo, times in enc_by_algo.items():
        enc_avg = sum(times["encryption_times"]) / len(times["encryption_times"])
        dec_avg = sum(times["decryption_times"]) / len(times["decryption_times"])
        encryption_comparison.append({
            "algorithm": algo,
            "avg_encryption_time": round(enc_avg, 3),
            "avg_decryption_time": round(dec_avg, 3),
            "count": len(times["encryption_times"]),
        })

    condition_vs_algorithm = []
    for m in messages[-100:]:
        condition = "poor" if m.network_score >= 60 else "moderate" if m.network_score >= 30 else "good"
        condition_vs_algorithm.append({
            "timestamp": m.timestamp.isoformat(),
            "condition": condition,
            "algorithm": m.algorithm_used,
            "network_score": m.network_score,
            "latency": m.latency,
            "bandwidth": m.bandwidth,
            "packet_loss": m.packet_loss,
            "reason": m.selection_reason,
        })

    transfer_speed = [
        {
            "timestamp": m.timestamp.isoformat(),
            "transfer_speed": m.transfer_speed or 0,
            "algorithm": m.algorithm_used,
            "type": "message",
        }
        for m in messages
    ]
    transfer_speed += [
        {
            "timestamp": f.timestamp.isoformat(),
            "transfer_speed": f.transfer_speed or 0,
            "algorithm": f.algorithm_used,
            "type": "file",
        }
        for f in files
    ]
    transfer_speed.sort(key=lambda x: x["timestamp"])

    return jsonify({
        "bandwidth_over_time": bandwidth_over_time,
        "latency_over_time": latency_over_time,
        "algorithm_timeline": algorithm_timeline[-100:],
        "encryption_comparison": encryption_comparison,
        "condition_vs_algorithm": condition_vs_algorithm,
        "transfer_speed": transfer_speed[-100:],
    })


@analytics_bp.route("/switching-logs", methods=["GET"])
@jwt_required()
def switching_logs():
    logs = (
        NetworkLog.query.filter(NetworkLog.previous_algorithm.isnot(None))
        .order_by(NetworkLog.timestamp.desc())
        .limit(50)
        .all()
    )
    return jsonify({"logs": [l.to_dict() for l in logs]})


@analytics_bp.route("/performance", methods=["GET"])
@jwt_required()
def performance_metrics():
    messages = Message.query.order_by(Message.timestamp.desc()).limit(50).all()
    return jsonify({
        "recent_messages": [
            {
                **m.to_dict(),
                "condition": (
                    "poor" if m.network_score >= 60
                    else "moderate" if m.network_score >= 30
                    else "good"
                ),
            }
            for m in messages
        ],
    })
