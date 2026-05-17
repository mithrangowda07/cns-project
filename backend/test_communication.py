#!/usr/bin/env python3
"""Integration test: login both devices, connect sockets, send message, verify delivery."""

import sys
import time

import requests
import socketio

BASE = "http://localhost:5000"


def login(username, password):
    r = requests.post(f"{BASE}/api/auth/login", json={"username": username, "password": password})
    r.raise_for_status()
    data = r.json()
    return data["access_token"], data["user"]["username"]


def main():
    print("=== Device communication test ===\n")

    try:
        token1, user1 = login("device1", "password1")
        token2, user2 = login("device2", "password2")
    except Exception as e:
        print(f"FAIL: Login failed - is backend running on {BASE}? {e}")
        sys.exit(1)

    print(f"OK: Logged in {user1} and {user2}")

    received = {user1: [], user2: []}

    def make_client(token, username):
        client = socketio.Client()
        @client.event
        def connect():
            print(f"OK: {username} socket connected")
        @client.event
        def connect_error(data):
            print(f"FAIL: {username} connect_error: {data}")
        @client.on("new_message")
        def on_message(msg):
            received[username].append(msg)
            print(f"  [{username}] received: {msg.get('message', msg.get('filename'))}")
        @client.on("network_update")
        def on_network(data):
            print(f"  [{username}] network: latency={data.get('latency')} algo={data.get('algorithm')}")
        client.connect(BASE, auth={"token": token}, transports=["polling", "websocket"])
        return client

    c1 = make_client(token1, user1)
    c2 = make_client(token2, user2)
    time.sleep(1)

    # Test network update
    c1.emit("update_network", {"preset": "poor"})
    time.sleep(0.5)

    # Test message device1 -> device2
    test_msg = f"Hello from {user1} at {time.time()}"
    c1.emit("send_message", {"message": test_msg})
    time.sleep(2)

    c2_msg = [m for m in received[user2] if m.get("message") == test_msg]
    c1_msg = [m for m in received[user1] if m.get("message") == test_msg]

    if c2_msg:
        print(f"\nOK: {user2} received message from {user1}")
    else:
        print(f"\nFAIL: {user2} did NOT receive message. Got: {received[user2]}")

    if c1_msg:
        print(f"OK: {user1} got own message echo")
    else:
        print(f"WARN: {user1} did not get message echo (may still be ok)")

    # Reverse direction
    test_msg2 = f"Reply from {user2}"
    c2.emit("send_message", {"message": test_msg2})
    time.sleep(2)

    if any(m.get("message") == test_msg2 for m in received[user1]):
        print(f"OK: {user1} received reply from {user2}")
    else:
        print(f"FAIL: {user1} did NOT receive reply")

    c1.disconnect()
    c2.disconnect()

    if c2_msg and any(m.get("message") == test_msg2 for m in received[user1]):
        print("\n=== ALL TESTS PASSED ===")
        sys.exit(0)
    print("\n=== SOME TESTS FAILED ===")
    sys.exit(1)


if __name__ == "__main__":
    main()
