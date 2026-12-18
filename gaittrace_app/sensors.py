"""Data sources (real BLE wearable, or clearly labelled simulation) and the
SensorHub that fans samples out to the live view and the recorder.

The BLE logic mirrors hardware/collect_ble_imu_v2.py: scan for the
advertised name, subscribe to the Nordic UART TX characteristic and
unpack 20-byte '<II6h' packets.
"""

import asyncio
import math
import random
import struct
import time
from collections import deque

from .config import (
    ACCEL_SCALE, DEVICE_NAME, GYRO_SCALE, NOMINAL_INTERVAL_MS, PACKET_FORMAT,
    PACKET_SIZE, TX_UUID,
)

assert struct.calcsize(PACKET_FORMAT) == PACKET_SIZE


class SensorHub:
    LIVE_SECONDS = 30

    def __init__(self):
        self.source = None          # BleSource | DemoSource
        self.mode = None            # "wearable" | "simulated"
        self.state = "idle"         # idle|scanning|connecting|streaming|reconnecting|error
        self.message = ""
        self.device_address = None
        self.condition = "unlabeled"
        self.recorder = None
        self.live = deque(maxlen=int(self.LIVE_SECONDS * 1000 / NOMINAL_INTERVAL_MS) + 50)
        self.pending = []
        self.recent_ts = deque(maxlen=120)
        self.reset_stream_stats()
        self.listeners = set()      # callables(state_dict) for state pushes

    def reset_stream_stats(self):
        self.received = 0
        self.invalid = 0
        self.stream_missing = 0
        self.last_seq = None
        self.last_packet_host = None
        self.connected_since = None

    # --------------------------------------------------------------
    def ingest_packet(self, data: bytes, host_unix: float):
        if len(data) != PACKET_SIZE:
            self.invalid += 1
            return
        seq, ts, ax, ay, az, gx, gy, gz = struct.unpack(PACKET_FORMAT, data)
        self.ingest(seq, ts, ax / ACCEL_SCALE, ay / ACCEL_SCALE, az / ACCEL_SCALE,
                    gx / GYRO_SCALE, gy / GYRO_SCALE, gz / GYRO_SCALE, host_unix)

    def ingest(self, seq, ts, ax, ay, az, gx, gy, gz, host_unix):
        if self.last_seq is not None and seq > self.last_seq + 1:
            self.stream_missing += seq - self.last_seq - 1
        self.last_seq = seq
        self.received += 1
        self.last_packet_host = host_unix
        self.recent_ts.append(ts)

        gap, status = 0, "ok"
        if self.recorder is not None:
            gap, status = self.recorder.add_sample(seq, ts, ax, ay, az, gx, gy, gz, host_unix)

        row = [seq, ts, round(ax, 3), round(ay, 3), round(az, 3),
               round(gx, 1), round(gy, 1), round(gz, 1),
               round(host_unix, 3), self.condition,
               1 if self.recorder is not None else 0, gap]
        self.live.append(row)
        self.pending.append(row)

    def live_rate(self):
        """Rate from device timestamps over the most recent packets."""
        if len(self.recent_ts) < 5:
            return 0.0
        span = (self.recent_ts[-1] - self.recent_ts[0]) / 1000.0
        return (len(self.recent_ts) - 1) / span if span > 0 else 0.0

    def on_reconnected(self):
        """Firmware restarts sequence numbers on a new connection."""
        self.last_seq = None
        if self.recorder is not None:
            self.recorder.expect_sequence_reset()
            self.recorder.log_event("ble_reconnected")

    def on_disconnected(self):
        if self.recorder is not None:
            self.recorder.log_event("ble_disconnected")
            self.recorder.flush()


class BleSource:
    """Real GaitTrace-V2 wearable via Bleak, with automatic reconnect."""

    def __init__(self, hub: SensorHub):
        self.hub = hub
        self.client = None
        self.want_connected = False
        self._task = None
        self._had_connection = False

    async def start(self):
        self.want_connected = True
        self._task = asyncio.create_task(self._run())

    async def _run(self):
        from bleak import BleakClient, BleakScanner

        hub = self.hub
        while self.want_connected:
            try:
                hub.state = "reconnecting" if self._had_connection else "scanning"
                hub.message = f"Searching for {DEVICE_NAME}…"
                device = await BleakScanner.find_device_by_filter(
                    lambda d, adv: (adv.local_name or d.name) == DEVICE_NAME,
                    timeout=10.0,
                )
                if not self.want_connected:
                    break
                if device is None:
                    hub.message = (f"{DEVICE_NAME} not found. Is it powered and "
                                   "not connected to another app? Retrying…")
                    await asyncio.sleep(1.0)
                    continue

                hub.state = "connecting"
                hub.message = "Connecting…"
                disconnected = asyncio.Event()
                self.client = BleakClient(
                    device, disconnected_callback=lambda _c: disconnected.set()
                )
                await self.client.connect()
                hub.device_address = str(device.address)

                def handler(_sender, data):
                    hub.ingest_packet(bytes(data), time.time())

                await self.client.start_notify(TX_UUID, handler)
                if self._had_connection:
                    hub.on_reconnected()
                self._had_connection = True
                hub.state = "streaming"
                hub.message = "Receiving data"
                hub.connected_since = hub.connected_since or time.time()

                await disconnected.wait()
                if self.want_connected:
                    hub.on_disconnected()
                    hub.state = "reconnecting"
                    hub.message = "Connection lost. Reconnecting…"
            except asyncio.CancelledError:
                break
            except Exception as exc:  # keep trying; surface the error
                if self.want_connected:
                    hub.state = "reconnecting" if self._had_connection else "error"
                    hub.message = f"Bluetooth error: {exc}. Retrying…"
                    await asyncio.sleep(2.0)

    async def stop(self):
        self.want_connected = False
        try:
            if self.client is not None and self.client.is_connected:
                try:
                    await self.client.stop_notify(TX_UUID)
                except Exception:
                    pass
                await self.client.disconnect()
        finally:
            if self._task:
                self._task.cancel()
            self.hub.state = "idle"
            self.hub.message = "Disconnected"


class DemoSource:
    """SIMULATED data for rehearsing the interface without the wearable.

    Everything produced here is tagged source="simulated" and saved to
    recordings/platform_demo/, never alongside real participant data.
    """

    CADENCE = {"normal": 0.9, "slow": 0.65, "brisk": 1.15, "transition": 0.4,
               "standing": 0.0, "unlabeled": 0.8}
    AMPLITUDE = {"normal": 1.0, "slow": 0.6, "brisk": 1.5, "transition": 0.35,
                 "standing": 0.0, "unlabeled": 0.9}

    def __init__(self, hub: SensorHub):
        self.hub = hub
        self._task = None

    async def start(self):
        self.hub.state = "streaming"
        self.hub.message = "Simulated data (demo mode)"
        self.hub.device_address = "SIMULATED"
        self.hub.connected_since = time.time()
        self._task = asyncio.create_task(self._run())

    async def _run(self):
        seq = 0
        ts = 100_000
        phase = 0.0
        amp = 0.0
        rng = random.Random(7)
        next_t = time.monotonic()
        while True:
            c = self.hub.condition
            f = self.CADENCE.get(c, 0.8)
            target = self.AMPLITUDE.get(c, 0.8)
            amp += (target - amp) * 0.08
            phase += 2 * math.pi * f * NOMINAL_INTERVAL_MS / 1000
            s = math.sin(phase)
            s2 = math.sin(2 * phase + 0.6)
            n = lambda k: rng.gauss(0, k)
            ax = amp * (0.35 * s2 + 0.15 * s) + n(0.01)
            ay = amp * 0.2 * math.sin(phase + 1.2) + n(0.01)
            az = 1.0 + amp * (0.45 * max(0, s2) - 0.1) + n(0.01)
            gx = amp * 180 * s + n(1.0) + 1.2
            gy = amp * 40 * s2 + n(1.0) - 3.5
            gz = amp * 25 * math.sin(phase + 0.4) + n(1.0) + 1.7
            self.hub.ingest(seq, ts, ax, ay, az, gx, gy, gz, time.time())
            seq += 1
            ts += NOMINAL_INTERVAL_MS
            next_t += NOMINAL_INTERVAL_MS / 1000
            await asyncio.sleep(max(0.0, next_t - time.monotonic()))

    async def stop(self):
        if self._task:
            self._task.cancel()
        self.hub.state = "idle"
        self.hub.message = "Disconnected"
