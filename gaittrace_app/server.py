"""GaitTrace platform server.

Run from the repository root:
    python -m gaittrace_app.server            # MacBook + phone on same Wi-Fi/hotspot
    python -m gaittrace_app.server --local    # this Mac only

The server is the only thing that talks to the wearable (via Bleak). Phones
and browsers send commands over HTTP and receive live data over a WebSocket.
"""

import argparse
import asyncio
import json
import secrets
import socket
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import analysis, sessions
from .config import (
    APP_DIR, APP_VERSION, CONDITION_IDS, CONDITIONS, DEVICE_NAME, PACKET_FORMAT,
    PARTICIPANTS, SESSION_TYPES, TX_UUID,
)
from .recorder import SessionRecorder, mark_stale_sessions_interrupted
from .sensors import BleSource, DemoSource, SensorHub

STATIC = APP_DIR / "static"
KEY_FILE = APP_DIR / ".access_key"

hub = SensorHub()
clients: set = set()
ACCESS_KEY = None
SERVER_URLS = {}


def load_access_key():
    if KEY_FILE.exists():
        return KEY_FILE.read_text().strip()
    key = secrets.token_urlsafe(9)
    KEY_FILE.write_text(key)
    return key


def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))  # no packet is sent
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return None


# ---------------------------------------------------------------------------
def state_dict():
    rec = hub.recorder
    now = time.time()
    return {
        "type": "state",
        "server_time": now,
        "connection": {
            "mode": hub.mode,
            "state": hub.state,
            "message": hub.message,
            "device": hub.device_address,
            "received": hub.received,
            "invalid_packets": hub.invalid,
            "stream_missing": hub.stream_missing,
            "live_rate_hz": round(hub.live_rate(), 2),
            "last_packet_age_s": (round(now - hub.last_packet_host, 2)
                                  if hub.last_packet_host else None),
        },
        "condition": hub.condition,
        "recording": None if rec is None else {
            "session_id": rec.session_id,
            "participant_id": rec.meta["participant_id"],
            "session_type": rec.meta["session_type"],
            "source": rec.meta["source"],
            "started_unix": rec.start_unix,
            "stats": rec.stats(),
            "timeline": rec.timeline[-200:],
        },
    }


async def broadcaster():
    last_state = 0.0
    while True:
        await asyncio.sleep(0.1)
        batch, hub.pending = hub.pending, []
        now = time.monotonic()
        msgs = []
        if batch:
            msgs.append(json.dumps({"type": "samples", "rows": batch}))
        if now - last_state > 0.5:
            msgs.append(json.dumps(state_dict()))
            last_state = now
        if not msgs or not clients:
            continue
        dead = []
        for ws in list(clients):
            try:
                for m in msgs:
                    await ws.send_text(m)
            except Exception:
                dead.append(ws)
        for ws in dead:
            clients.discard(ws)


async def push_state():
    msg = json.dumps(state_dict())
    for ws in list(clients):
        try:
            await ws.send_text(msg)
        except Exception:
            clients.discard(ws)


@asynccontextmanager
async def lifespan(app):
    fixed = mark_stale_sessions_interrupted()
    if fixed:
        print(f"Marked interrupted sessions: {fixed}")
    task = asyncio.create_task(broadcaster())
    yield
    task.cancel()
    if hub.recorder is not None:
        hub.recorder.stop(reason="server shutdown")
        hub.recorder = None
    if hub.source is not None:
        await hub.source.stop()


app = FastAPI(title="GaitTrace", version=APP_VERSION, lifespan=lifespan)


def _is_local(host):
    return host in ("127.0.0.1", "::1", "localhost")


@app.middleware("http")
async def access_guard(request: Request, call_next):
    host = request.client.host if request.client else ""
    if _is_local(host) or request.url.path.startswith("/vendor"):
        return await call_next(request)
    key = request.query_params.get("key")
    if key == ACCESS_KEY:
        resp = RedirectResponse(url=request.url.path or "/")
        resp.set_cookie("gt_key", ACCESS_KEY, max_age=60 * 60 * 24 * 30, samesite="strict")
        return resp
    if request.cookies.get("gt_key") == ACCESS_KEY:
        return await call_next(request)
    return JSONResponse({"detail": "Access key required. Scan the QR code shown on the Mac."},
                        status_code=401)


# ---------------------------------------------------------------------------
class ConnectBody(BaseModel):
    mode: str = "wearable"  # or "simulated"


class StartBody(BaseModel):
    participant_id: str
    session_type: str = "experimental"
    notes: str = ""
    initial_condition: str = "unlabeled"


class ConditionBody(BaseModel):
    condition: str


class MetaBody(BaseModel):
    session_type: str | None = None
    notes: str | None = None
    exclude_from_analysis: bool | None = None


@app.get("/api/config")
def api_config():
    return {
        "version": APP_VERSION,
        "participants": PARTICIPANTS,
        "conditions": CONDITIONS,
        "session_types": SESSION_TYPES,
        "protocol": {"device_name": DEVICE_NAME, "tx_uuid": TX_UUID, "format": PACKET_FORMAT},
        "phone_url": SERVER_URLS.get("phone"),
    }


@app.get("/api/state")
def api_state():
    return state_dict()


@app.post("/api/connect")
async def api_connect(body: ConnectBody):
    if hub.recorder is not None:
        raise HTTPException(409, "Stop the recording before changing the data source.")
    if hub.source is not None:
        await hub.source.stop()
    hub.reset_stream_stats()
    hub.live.clear()
    if body.mode == "simulated":
        hub.mode = "simulated"
        hub.source = DemoSource(hub)
    elif body.mode == "wearable":
        hub.mode = "wearable"
        hub.source = BleSource(hub)
    else:
        raise HTTPException(400, "mode must be 'wearable' or 'simulated'")
    await hub.source.start()
    await push_state()
    return state_dict()


@app.post("/api/disconnect")
async def api_disconnect():
    if hub.recorder is not None:
        raise HTTPException(409, "Stop the recording first.")
    if hub.source is not None:
        await hub.source.stop()
    hub.source = None
    hub.mode = None
    await push_state()
    return state_dict()


def _protocol_info():
    return {"device_name": DEVICE_NAME, "tx_uuid": TX_UUID, "packet_format": PACKET_FORMAT,
            "accel_units": "g (raw/1000)", "gyro_units": "deg/s (raw/10)",
            "device_address": hub.device_address}


@app.post("/api/recording/start")
async def api_start(body: StartBody):
    if hub.recorder is not None:
        raise HTTPException(409, "Already recording.")
    if hub.state != "streaming":
        raise HTTPException(409, "Connect to the wearable (or demo mode) and wait for data first.")
    if body.participant_id not in {p["id"] for p in PARTICIPANTS}:
        raise HTTPException(400, "Unknown participant.")
    if body.session_type not in SESSION_TYPES:
        raise HTTPException(400, "Unknown session type.")
    if body.initial_condition not in CONDITION_IDS:
        raise HTTPException(400, "Unknown condition.")
    hub.condition = body.initial_condition
    source = "simulated" if hub.mode == "simulated" else "wearable"
    hub.recorder = SessionRecorder(body.participant_id, body.session_type, source,
                                   body.notes.strip()[:500], body.initial_condition,
                                   _protocol_info())
    await push_state()
    return state_dict()


@app.post("/api/recording/stop")
async def api_stop():
    if hub.recorder is None:
        raise HTTPException(409, "Not recording.")
    rec, hub.recorder = hub.recorder, None
    meta = rec.stop()
    await push_state()
    return {"saved": meta}


@app.post("/api/condition")
async def api_condition(body: ConditionBody):
    host_unix = time.time()  # exact host receipt time of the command
    if body.condition not in CONDITION_IDS:
        raise HTTPException(400, "Unknown condition.")
    hub.condition = body.condition
    if hub.recorder is not None:
        hub.recorder.set_condition(body.condition, host_unix)
    await push_state()
    return {"condition": body.condition, "host_unix_s": host_unix,
            "recorded": hub.recorder is not None}


@app.get("/api/sessions")
def api_sessions(participant: str | None = None, legacy: bool = True, demo: bool = True):
    return [sessions.public(s) for s in
            sessions.list_sessions(participant, include_legacy=legacy, include_demo=demo)]


def _get(session_id):
    m = sessions.get_session(session_id)
    if m is None:
        raise HTTPException(404, "Session not found")
    return m


@app.get("/api/sessions/{session_id}")
def api_session(session_id: str):
    return sessions.session_payload(_get(session_id))


@app.patch("/api/sessions/{session_id}")
def api_session_update(session_id: str, body: MetaBody):
    if hub.recorder is not None and hub.recorder.session_id == session_id:
        raise HTTPException(409, "Session is still recording.")
    try:
        return sessions.update_metadata(session_id, body.model_dump(exclude_none=True))
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/sessions/{session_id}/download/{kind}")
def api_download(session_id: str, kind: str):
    meta = _get(session_id)
    files = sessions.session_files(meta)
    if kind not in files or not files[kind].exists():
        raise HTTPException(404, "File not available")
    p = files[kind]
    name = f"{session_id}_{p.name}" if meta["kind"] == "platform" else p.name
    return FileResponse(p, filename=name)


@app.get("/api/analysis/participant/{pid}")
def api_analysis_participant(pid: str):
    return analysis.participant_summary(pid)


@app.get("/api/analysis/session/{session_id}")
def api_analysis_session(session_id: str):
    meta = _get(session_id)
    if meta["kind"] == "legacy":
        return {"ready": False, "reason": "Legacy hardware-validation recordings are not scored "
                "against participant gait models."}
    return analysis.score_session(meta)


@app.get("/api/ml_results")
def api_ml_results():
    return analysis.existing_ml_results()


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    host = ws.client.host if ws.client else ""
    if not _is_local(host) and ws.cookies.get("gt_key") != ACCESS_KEY:
        await ws.close(code=4401)
        return
    await ws.accept()
    clients.add(ws)
    try:
        await ws.send_text(json.dumps(state_dict()))
        await ws.send_text(json.dumps({"type": "samples", "rows": list(hub.live), "backfill": True}))
        while True:
            await ws.receive_text()  # keepalive pings from client
    except WebSocketDisconnect:
        pass
    finally:
        clients.discard(ws)


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})


app.mount("/", StaticFiles(directory=STATIC), name="static")


def main():
    global ACCESS_KEY
    ap = argparse.ArgumentParser(description="GaitTrace platform")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--local", action="store_true", help="Only this Mac (no phone access)")
    args = ap.parse_args()
    ACCESS_KEY = load_access_key()
    host = "127.0.0.1" if args.local else "0.0.0.0"
    ip = None if args.local else lan_ip()
    SERVER_URLS["phone"] = f"http://{ip}:{args.port}/?key={ACCESS_KEY}" if ip else None

    print("\n  GaitTrace platform", APP_VERSION)
    print(f"  Mac:    http://localhost:{args.port}")
    if SERVER_URLS["phone"]:
        print(f"  Phone:  {SERVER_URLS['phone']}")
        print("          (same Wi-Fi or hotspot; the QR code is on the Overview page)")
    print()
    import uvicorn
    uvicorn.run(app, host=host, port=args.port, loop="asyncio", log_level="warning")


if __name__ == "__main__":
    main()
