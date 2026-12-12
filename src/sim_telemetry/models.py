"""Core data structures for flight simulator telemetry and tolerance bands."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class TelemetryFrame:
    """Single timestamped snapshot of flight dynamics and control state."""

    timestamp_s: float
    ias_kt: float
    altitude_ft: float
    pitch_deg: float
    bank_deg: float
    heading_deg: float
    vs_fpm: float = 0.0
    rpm: float = 2300.0
    throttle_pct: float = 75.0
    elevator_pct: float = 0.0
    aileron_pct: float = 0.0

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "TelemetryFrame":
        return cls(
            timestamp_s=float(raw["timestamp_s"]),
            ias_kt=float(raw["ias_kt"]),
            altitude_ft=float(raw["altitude_ft"]),
            pitch_deg=float(raw["pitch_deg"]),
            bank_deg=float(raw["bank_deg"]),
            heading_deg=float(raw["heading_deg"]),
            vs_fpm=float(raw.get("vs_fpm", 0.0)),
            rpm=float(raw.get("rpm", 2300.0)),
            throttle_pct=float(raw.get("throttle_pct", 75.0)),
            elevator_pct=float(raw.get("elevator_pct", 0.0)),
            aileron_pct=float(raw.get("aileron_pct", 0.0)),
        )

    def to_dict(self) -> dict[str, float]:
        return asdict(self)


@dataclass(frozen=True)
class ToleranceSpec:
    """Configurable engineering pass/fail envelope for automated flight tests."""

    target_ias_kt: float = 105.0
    ias_tolerance_kt: float = 3.0
    target_pitch_deg: float = 5.0
    pitch_tolerance_deg: float = 1.5
    max_bank_excursion_deg: float = 3.0
    max_overshoot_pct: float = 20.0
    max_settling_time_s: float = 10.0
