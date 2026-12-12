"""Live UDP ingestion and offline synthetic step-response flight sources."""

from __future__ import annotations

import json
import math
import socket
import time
from typing import Iterator

from .models import TelemetryFrame


class SyntheticFlightSource:
    """Generates a deterministic closed-loop pitch and airspeed step response.

    Useful for validating logging pipelines, tolerance evaluators, and HTML plot
    renderers without requiring a running Prepar3D, MSFS, or X-Plane instance.
    """

    def __init__(
        self,
        duration_s: float = 20.0,
        rate_hz: float = 20.0,
        initial_ias_kt: float = 95.0,
        target_ias_kt: float = 105.0,
        initial_pitch_deg: float = 2.0,
        target_pitch_deg: float = 5.0,
        step_time_s: float = 2.0,
        base_altitude_ft: float = 3500.0,
        heading_deg: float = 270.0,
    ) -> None:
        self.duration_s = duration_s
        self.rate_hz = rate_hz
        self.initial_ias_kt = initial_ias_kt
        self.target_ias_kt = target_ias_kt
        self.initial_pitch_deg = initial_pitch_deg
        self.target_pitch_deg = target_pitch_deg
        self.step_time_s = step_time_s
        self.base_altitude_ft = base_altitude_ft
        self.heading_deg = heading_deg

    @staticmethod
    def _second_order_step(tau: float, zeta: float, wn: float) -> float:
        """Unit step response for an underdamped second-order system (0 < zeta < 1)."""
        if tau <= 0.0:
            return 0.0
        wd = wn * math.sqrt(max(1.0 - zeta * zeta, 1e-6))
        phi = math.acos(max(min(zeta, 0.9999), 0.0001))
        envelope = math.exp(-zeta * wn * tau) / math.sqrt(max(1.0 - zeta * zeta, 1e-6))
        return 1.0 - envelope * math.sin(wd * tau + phi)

    def stream(self) -> Iterator[TelemetryFrame]:
        steps = int(self.duration_s * self.rate_hz) + 1
        dt = 1.0 / self.rate_hz
        altitude = self.base_altitude_ft
        for idx in range(steps):
            t = round(idx * dt, 4)
            tau = t - self.step_time_s
            pitch_resp = self._second_order_step(tau, zeta=0.62, wn=1.15)
            ias_resp = self._second_order_step(tau, zeta=0.72, wn=0.65)

            pitch = self.initial_pitch_deg + (self.target_pitch_deg - self.initial_pitch_deg) * pitch_resp
            ias = self.initial_ias_kt + (self.target_ias_kt - self.initial_ias_kt) * ias_resp
            bank = 0.65 * math.sin(0.9 * t) * math.exp(-0.12 * t)
            vs_fpm = max(-800.0, min(1400.0, (pitch - 1.8) * 145.0))
            altitude += (vs_fpm / 60.0) * dt
            elevator = (self.target_pitch_deg - pitch) * 3.5 + 4.0
            throttle = min(100.0, max(35.0, 72.0 + (self.target_ias_kt - ias) * 1.4))

            yield TelemetryFrame(
                timestamp_s=t,
                ias_kt=round(ias, 3),
                altitude_ft=round(altitude, 2),
                pitch_deg=round(pitch, 3),
                bank_deg=round(bank, 3),
                heading_deg=round((self.heading_deg + 0.15 * math.sin(0.3 * t)) % 360.0, 2),
                vs_fpm=round(vs_fpm, 1),
                rpm=round(2150.0 + throttle * 4.5, 1),
                throttle_pct=round(throttle, 2),
                elevator_pct=round(elevator, 2),
                aileron_pct=round(-bank * 1.2, 2),
            )


class UdpTelemetrySource:
    """Receives newline-delimited JSON or CSV telemetry datagrams over UDP."""

    def __init__(self, host: str = "127.0.0.1", port: int = 49005, timeout_s: float = 0.25) -> None:
        self.host = host
        self.port = port
        self.timeout_s = timeout_s

    @staticmethod
    def parse_packet(payload: bytes, fallback_t: float) -> TelemetryFrame:
        text = payload.decode("utf-8").strip()
        if text.startswith("{"):
            data = json.loads(text)
            data.setdefault("timestamp_s", fallback_t)
            return TelemetryFrame.from_dict(data)
        parts = [p.strip() for p in text.split(",")]
        if len(parts) < 6:
            raise ValueError(f"Expected JSON object or >=6 CSV fields, got: {text!r}")
        return TelemetryFrame(
            timestamp_s=float(parts[0]),
            ias_kt=float(parts[1]),
            altitude_ft=float(parts[2]),
            pitch_deg=float(parts[3]),
            bank_deg=float(parts[4]),
            heading_deg=float(parts[5]),
            vs_fpm=float(parts[6]) if len(parts) > 6 else 0.0,
        )

    def capture(self, duration_s: float = 30.0) -> list[TelemetryFrame]:
        frames: list[TelemetryFrame] = []
        start = time.monotonic()
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind((self.host, self.port))
            sock.settimeout(self.timeout_s)
            while (time.monotonic() - start) < duration_s:
                try:
                    data, _ = sock.recvfrom(4096)
                except TimeoutError:
                    continue
                elapsed = round(time.monotonic() - start, 4)
                try:
                    frames.append(self.parse_packet(data, fallback_t=elapsed))
                except (ValueError, KeyError, json.JSONDecodeError):
                    continue
        return frames
