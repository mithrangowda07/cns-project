"""Weighted decision engine for cryptographic algorithm selection."""

from config import Config
from services.qos_service import QoSService

ALGORITHM_AES = "AES"
ALGORITHM_AES_RSA = "AES+RSA"
ALGORITHM_ECC = "ECC"


class DecisionEngine:
    """Selects encryption algorithm based on network quality score."""

    def __init__(self, qos: QoSService = None):
        self.qos = qos or QoSService()

    def select_algorithm(
        self,
        latency: float = None,
        bandwidth: float = None,
        packet_loss: float = None,
    ) -> dict:
        state = self.qos.get_state()
        lat = latency if latency is not None else state["latency"]
        bw = bandwidth if bandwidth is not None else state["bandwidth"]
        loss = packet_loss if packet_loss is not None else state["packet_loss"]

        score = QoSService.compute_network_score(lat, bw, loss)
        algorithm, reason = self._resolve_algorithm(score, lat, bw, loss)

        return {
            "algorithm": algorithm,
            "network_score": score,
            "latency": lat,
            "bandwidth": bw,
            "packet_loss": loss,
            "selection_reason": reason,
        }

    def _resolve_algorithm(
        self, score: float, latency: float, bandwidth: float, packet_loss: float
    ) -> tuple[str, str]:
        high = Config.SCORE_HIGH_THRESHOLD
        moderate = Config.SCORE_MODERATE_THRESHOLD

        if score >= high:
            algo = ALGORITHM_AES
            reason = (
                f"{algo} selected because network_score={score} (high/poor). "
                f"Fastest encryption for poor networks. "
                f"Conditions: latency={latency}ms, bandwidth={bandwidth}Mbps, "
                f"packet_loss={packet_loss}%."
            )
        elif score >= moderate:
            algo = ALGORITHM_AES_RSA
            reason = (
                f"{algo} selected because network_score={score} (moderate). "
                f"Balanced security and speed. "
                f"Conditions: latency={latency}ms, bandwidth={bandwidth}Mbps, "
                f"packet_loss={packet_loss}%."
            )
        else:
            algo = ALGORITHM_ECC
            reason = (
                f"{algo} selected because network_score={score} (low/good). "
                f"Higher security under good network. "
                f"Conditions: latency={latency}ms, bandwidth={bandwidth}Mbps, "
                f"packet_loss={packet_loss}%."
            )
        return algo, reason


from services.qos_service import qos_service as _qos

decision_engine = DecisionEngine(_qos)
