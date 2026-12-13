"""CSV, JSONL, and zero-dependency dark-HUD HTML/SVG report generators."""

from __future__ import annotations

import csv
import html
import json
from pathlib import Path

from .analyzer import EnvelopeMetrics
from .models import TelemetryFrame, ToleranceSpec

CSV_FIELDS = [
    "timestamp_s",
    "ias_kt",
    "altitude_ft",
    "pitch_deg",
    "bank_deg",
    "heading_deg",
    "vs_fpm",
    "rpm",
    "throttle_pct",
    "elevator_pct",
    "aileron_pct",
]


def write_csv(frames: list[TelemetryFrame], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for frame in frames:
            writer.writerow(frame.to_dict())
    return path


def write_jsonl(frames: list[TelemetryFrame], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for frame in frames:
            handle.write(json.dumps(frame.to_dict()) + "\n")
    return path


def _svg_line_chart(
    times: list[float],
    values: list[float],
    title: str,
    unit: str,
    color: str,
    target: float | None = None,
    tolerance: float | None = None,
) -> str:
    width, height = 640, 180
    pad_l, pad_r, pad_t, pad_b = 54, 18, 28, 30
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    t_min, t_max = min(times), max(times)
    t_span = max(t_max - t_min, 1e-6)
    candidates = list(values)
    if target is not None:
        candidates.append(target)
        if tolerance is not None:
            candidates.extend([target - tolerance, target + tolerance])
    v_min, v_max = min(candidates), max(candidates)
    v_pad = max((v_max - v_min) * 0.14, 0.5)
    v_lo, v_hi = v_min - v_pad, v_max + v_pad
    v_span = max(v_hi - v_lo, 1e-6)

    def sx(t: float) -> float:
        return pad_l + ((t - t_min) / t_span) * plot_w

    def sy(v: float) -> float:
        return pad_t + (1.0 - (v - v_lo) / v_span) * plot_h

    pts = " ".join(f"{sx(t):.1f},{sy(v):.1f}" for t, v in zip(times, values))
    band_svg = ""
    if target is not None and tolerance is not None:
        y_top = sy(target + tolerance)
        y_bot = sy(target - tolerance)
        band_svg = (
            f'<rect x="{pad_l}" y="{y_top:.1f}" width="{plot_w}" height="{max(y_bot - y_top, 1.0):.1f}" '
            f'fill="rgba(59,224,166,0.12)" stroke="none"/>'
            f'<line x1="{pad_l}" y1="{sy(target):.1f}" x2="{pad_l + plot_w}" y2="{sy(target):.1f}" '
            f'stroke="#FFB23E" stroke-width="1.2" stroke-dasharray="5,4"/>'
        )

    return (
        f'<svg viewBox="0 0 {width} {height}" width="100%" style="background:#0c1218;border:1px solid #1e2c3a;border-radius:10px">'
        f'<text x="{pad_l}" y="18" fill="#d9e7f5" font-size="13" font-family="monospace">{html.escape(title)} ({html.escape(unit)})</text>'
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t + plot_h}" stroke="#2c3e50"/>'
        f'<line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{pad_l + plot_w}" y2="{pad_t + plot_h}" stroke="#2c3e50"/>'
        f'{band_svg}'
        f'<polyline fill="none" stroke="{color}" stroke-width="2.2" points="{pts}"/>'
        f'<text x="8" y="{pad_t + 10}" fill="#7f95ab" font-size="11" font-family="monospace">{v_hi:.1f}</text>'
        f'<text x="8" y="{pad_t + plot_h}" fill="#7f95ab" font-size="11" font-family="monospace">{v_lo:.1f}</text>'
        f'<text x="{pad_l}" y="{height - 8}" fill="#7f95ab" font-size="11" font-family="monospace">{t_min:.1f}s</text>'
        f'<text x="{pad_l + plot_w - 32}" y="{height - 8}" fill="#7f95ab" font-size="11" font-family="monospace">{t_max:.1f}s</text>'
        f"</svg>"
    )


def write_html_report(
    frames: list[TelemetryFrame],
    metrics: EnvelopeMetrics,
    spec: ToleranceSpec,
    path: Path,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    times = [f.timestamp_s for f in frames]
    ias_chart = _svg_line_chart(
        times, [f.ias_kt for f in frames], "Indicated Airspeed", "kt", "#3BE0A6", spec.target_ias_kt, spec.ias_tolerance_kt
    )
    pitch_chart = _svg_line_chart(
        times, [f.pitch_deg for f in frames], "Pitch Attitude", "deg", "#52B7FF", spec.target_pitch_deg, spec.pitch_tolerance_deg
    )
    alt_chart = _svg_line_chart(
        times, [f.altitude_ft for f in frames], "Pressure Altitude", "ft", "#FFB23E"
    )
    badge_bg = "#133a2c" if metrics.passed else "#461920"
    badge_fg = "#3BE0A6" if metrics.passed else "#FF6B7A"
    badge_text = "PASS: WITHIN TOLERANCE" if metrics.passed else "CHECK: OUT OF TOLERANCE"
    fail_html = ""
    if metrics.failures:
        items = "".join(f"<li>{html.escape(item)}</li>" for item in metrics.failures)
        fail_html = f'<ul style="color:#ff8a96;margin:8px 0 0 18px">{items}</ul>'

    doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Flight Telemetry Step-Response Report</title>
  <style>
    body {{ margin:0; padding:28px; background:#070a0d; color:#e6f0f8; font-family:system-ui,-apple-system,Segoe UI,sans-serif; }}
    .wrap {{ max-width:960px; margin:0 auto; }}
    .grid {{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:12px; margin:16px 0 20px; }}
    @media (max-width:640px) {{ .grid {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} }}
    .card {{ background:#0e161f; border:1px solid #1e2d3b; border-radius:10px; padding:12px 14px; }}
    .lbl {{ font-size:12px; color:#8ba1b8; }}
    .val {{ font-size:20px; font-weight:700; margin-top:4px; font-family:monospace; }}
    .charts {{ display:grid; gap:16px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap">
      <h1 style="margin:0;font-size:22px">Flight Telemetry Step-Response Report</h1>
      <span style="background:{badge_bg};color:{badge_fg};padding:6px 12px;border-radius:999px;font-family:monospace;font-size:12px;font-weight:700">{badge_text}</span>
    </div>
    {fail_html}
    <div class="grid">
      <div class="card"><div class="lbl">Samples / Duration</div><div class="val">{metrics.sample_count} / {metrics.duration_s:.1f}s</div></div>
      <div class="card"><div class="lbl">IAS Steady-State</div><div class="val">{metrics.ias_steady_state_kt:.2f} kt</div></div>
      <div class="card"><div class="lbl">Pitch Steady-State</div><div class="val">{metrics.pitch_steady_state_deg:.2f} deg</div></div>
      <div class="card"><div class="lbl">Pitch Overshoot</div><div class="val">{metrics.pitch_overshoot_pct:.1f}%</div></div>
      <div class="card"><div class="lbl">Settling Time (2%)</div><div class="val">{metrics.pitch_settling_time_s:.2f} s</div></div>
      <div class="card"><div class="lbl">Max Bank Excursion</div><div class="val">{metrics.max_abs_bank_deg:.2f} deg</div></div>
    </div>
    <div class="charts">
      {ias_chart}
      {pitch_chart}
      {alt_chart}
    </div>
  </div>
</body>
</html>
"""
    path.write_text(doc, encoding="utf-8")
    return path
