# Adaptive Cryptographic Algorithm Selection System

Full-stack web application that dynamically selects encryption algorithms (AES, AES+RSA, ECC) based on simulated network quality (latency, bandwidth, packet loss).

## Tech Stack

- **Backend:** Flask, Flask-SocketIO (gevent), Flask-JWT-Extended, SQLAlchemy, SQLite, PyCryptodome, cryptography
- **Frontend:** React, Vite, TailwindCSS, Socket.IO Client, Recharts, Framer Motion

## Prerequisites

- Python 3.10+
- Node.js 18+

## Setup

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Backend runs at **http://localhost:5000**

The SQLite database and demo users are created automatically on first run.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at **http://localhost:5173**

## Demo Users

| Username | Password   |
|----------|------------|
| device1  | password1  |
| device2  | password2  |

Open two browser windows (or normal + incognito), log in as each device, and chat in real time.

## Features

### Page 1 — Secure Communication (`/chat`)

- Real-time messaging via WebSocket (Flask-SocketIO)
- Simulated network controls (sliders + Good/Moderate/Poor presets)
- Weighted algorithm selection: `network_score = (latency × 0.4) + (packet_loss × 0.4) − (bandwidth × 0.2)`
- Animated algorithm switch notifications
- File upload (drag & drop supported)
- Live metrics sidebar and analytics panel

### Page 2 — Analytics Dashboard (`/analytics`)

- Summary cards (messages, files, algorithms, latency, encryption time)
- Six Recharts graphs (bandwidth, latency, algorithm timeline, encryption comparison, condition vs algorithm, transfer speed)
- Selection reason log per message

## Algorithm Selection

| Network Score | Algorithm | Use Case        |
|---------------|-----------|-----------------|
| ≥ 60 (high)   | AES       | Poor network    |
| 30–60         | AES+RSA   | Moderate        |
| < 30 (low)    | ECC       | Good network    |

## API Overview

| Method | Endpoint                    | Description              |
|--------|-----------------------------|--------------------------|
| POST   | `/api/auth/login`           | Login, get JWT           |
| GET    | `/api/auth/validate`        | Validate token           |
| GET    | `/api/messages/`            | Fetch message history    |
| POST   | `/api/messages/upload`      | Upload file              |
| GET    | `/api/network/current`      | Current network stats    |
| POST   | `/api/network/update`       | Update network simulation|
| GET    | `/api/analytics/summary`    | Dashboard summary        |
| GET    | `/api/analytics/graphs`     | Chart data               |

## WebSocket Events

- `update_network` — change simulated network
- `send_message` — send encrypted chat message
- `send_file` — send encrypted file
- `network_update` — broadcast network/algorithm state
- `new_message` — incoming message
- `algorithm_switch` — algorithm change notification

## Project Structure

```
cns_project/
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── models/
│   ├── routes/
│   ├── services/
│   ├── uploads/
│   └── database/
└── frontend/
    └── src/
        ├── components/
        ├── pages/
        ├── services/
        └── context/
```

## Testing the Adaptive Behavior

1. Log in as **device1** in one browser and **device2** in another.
2. On the chat page, click **Poor Network** — algorithm should switch to **AES**.
3. Send messages and observe encryption times in the left sidebar.
4. Click **Good Network** — algorithm should switch to **ECC** with an animated toast.
5. Open **Analytics** to view graphs and selection reasons.
