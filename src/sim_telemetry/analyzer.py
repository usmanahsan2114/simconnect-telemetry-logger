"""Step-response control metrics and flight-envelope tolerance evaluator."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math

from .models import TelemetryFrame, ToleranceSpec


@dataclass(frozen=True)
class EnvelopeMetrics:
    sample_count: int
    duration_s: float
    ias_steady_state_kt: float
    ias_steady_error_kt: float
    ias_rms_error_kt: float
    pitch_steady_state_deg: float
    pitch_steady_error_deg: float
    pitch_overshoot_pct: float
    pitch_settling_time_s: float
    max_abs_bank_deg: float
    passed: bool
    failures: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["failures"] = list(self.failures)
        return data


def evaluate_step_response(
    frames: list[TelemetryFrame],
    spec: ToleranceSpec,
    step_time_s: float = 2.0,
) -> EnvelopeMetrics:
    """Evaluates steady-state accuracy, overshoot, settling time, and tolerance bands."""
    if not frames:
        raise ValueError("Cannot evaluate an empty telemetry capture.")

    post_step = [f for f in frames if f.timestamp_s >= step_time_s] or frames
    tail_count = max(3, len(post_step) // 5)
    tail = post_step[-tail_count:]

    ias_ss = sum(f.ias_kt for f in tail) / len(tail)
    pitch_ss = sum(f.pitch_deg for f in tail) / len(tail)
    ias_err = ias_ss - spec.target_ias_kt
    pitch_err = pitch_ss - spec.target_pitch_deg
    ias_rms = math.sqrt(sum((f.ias_kt - spec.target_ias_kt) ** 2 for f in tail) / len(tail))

    initial_pitch = frames[0].pitch_deg
    step_delta = spec.target_pitch_deg - initial_pitch
    if abs(step_delta) > 1e-6:
        if step_delta > 0:
            peak_pitch = max(f.pitch_deg for f in post_step)
            overshoot = max(0.0, (peak_pitch - spec.target_pitch_deg) / step_delta * 100.0)
        else:
            trough_pitch = min(f.pitch_deg for f in post_step)
            overshoot = max(0.0, (spec.target_pitch_deg - trough_pitch) / abs(step_delta) * 100.0)
    else:
        overshoot = 0.0

    band = max(abs(step_delta) * 0.02, 0.15)
    settling_time = post_step[-1].timestamp_s - step_time_s
    for idx in range(len(post_step)):
        if all(abs(f.pitch_deg - spec.target_pitch_deg) <= band for f in post_step[idx:]):
            settling_time = max(0.0, post_step[idx].timestamp_s - step_time_s)
            break

    max_bank = max(abs(f.bank_deg) for f in frames)
    duration = frames[-1].timestamp_s - frames[0].timestamp_s

    failures: list[str] = []
    if abs(ias_err) > spec.ias_tolerance_kt:
        failures.append(f"IAS steady-state error {ias_err:+.2f} kt exceeds +/-{spec.ias_tolerance_kt:.2f} kt")
    if abs(pitch_err) > spec.pitch_tolerance_deg:
        failures.append(f"Pitch steady-state error {pitch_err:+.2f} deg exceeds +/-{spec.pitch_tolerance_deg:.2f} deg")
    if max_bank > spec.max_bank_excursion_deg:
        failures.append(f"Max bank excursion {max_bank:.2f} deg exceeds {spec.max_bank_excursion_deg:.2f} deg")
    if overshoot > spec.max_overshoot_pct:
        failures.append(f"Pitch overshoot {overshoot:.1f}% exceeds {spec.max_overshoot_pct:.1f}%")
    if settling_time > spec.max_settling_time_s:
        failures.append(f"Pitch settling time {settling_time:.2f} s exceeds {spec.max_settling_time_s:.2f} s")

    return EnvelopeMetrics(
        sample_count=len(frames),
        duration_s=round(duration, 3),
        ias_steady_state_kt=round(ias_ss, 3),
        ias_steady_error_kt=round(ias_err, 3),
        ias_rms_error_kt=round(ias_rms, 3),
        pitch_steady_state_deg=round(pitch_ss, 3),
        pitch_steady_error_deg=round(pitch_err, 3),
        pitch_overshoot_pct=round(overshoot, 2),
        pitch_settling_time_s=round(settling_time, 3),
        max_abs_bank_deg=round(max_bank, 3),
        passed=len(failures) == 0,
        failures=tuple(failures),
    )
