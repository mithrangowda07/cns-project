"""Network quality state and scoring for adaptive algorithm selection."""

from config import Config


class QoSService:
    """Maintains per-session simulated network parameters."""

    def __init__(self):
        self._state = {
            "latency": 50.0,
            "bandwidth": 50.0,
            "packet_loss": 1.0,
        }

    def get_state(self) -> dict:
        return dict(self._state)

    def update(self, latency: float = None, bandwidth: float = None, packet_loss: float = None) -> dict:
        if latency is not None:
            self._state["latency"] = float(latency)
        if bandwidth is not None:
            self._state["bandwidth"] = float(bandwidth)
        if packet_loss is not None:
            self._state["packet_loss"] = float(packet_loss)
        return self.get_state()

    def apply_preset(self, preset: str) -> dict:
        profile = Config.NETWORK_PRESETS.get(preset)
        if not profile:
            raise ValueError(f"Unknown preset: {preset}")
        self._state.update(profile)
        return self.get_state()

    @staticmethod
    def compute_network_score(latency: float, bandwidth: float, packet_loss: float) -> float:
        """
        Weighted scoring: higher score = poorer network.
        network_score = (latency * 0.4) + (packet_loss * 0.4) - (bandwidth * 0.2)
        """
        return round((latency * 0.4) + (packet_loss * 0.4) - (bandwidth * 0.2), 2)

    def compute_score(self) -> float:
        s = self._state
        return self.compute_network_score(s["latency"], s["bandwidth"], s["packet_loss"])

    def simulate_transfer_delay_ms(self) -> float:
        """Simulated transmission delay based on network params."""
        base = self._state["latency"]
        loss_penalty = self._state["packet_loss"] * 2
        bw_factor = max(1.0, 100.0 / max(self._state["bandwidth"], 0.1))
        return base + loss_penalty + (bw_factor * 0.5)

    def compute_transfer_speed_kbps(self, payload_bytes: int, total_time_ms: float) -> float:
        if total_time_ms <= 0:
            return 0.0
        seconds = total_time_ms / 1000.0
        bits = payload_bytes * 8
        return round((bits / 1000.0) / seconds, 2)


qos_service = QoSService()
