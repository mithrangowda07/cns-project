"""Shared helper utilities."""

DEVICE_PEERS = {
    "device1": "device2",
    "device2": "device1",
}


def get_peer(username: str) -> str | None:
    return DEVICE_PEERS.get(username)


def allowed_peer(sender: str, receiver: str) -> bool:
    return get_peer(sender) == receiver


def format_bytes(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"
