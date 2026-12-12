"""CLI entrypoint for live UDP capture or synthetic flight-test evaluation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .analyzer import evaluate_step_response
from .models import ToleranceSpec
from .report import write_csv, write_html_report, write_jsonl
from .sources import SyntheticFlightSource, UdpTelemetrySource


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sim-telemetry",
        description="Record flight simulator UDP telemetry and build step-response reports.",
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--simulate", action="store_true", help="Run built-in synthetic flight step-response test.")
    mode.add_argument("--udp-port", type=int, help="Listen for live UDP JSON/CSV packets on this port.")
    parser.add_argument("--udp-host", default="127.0.0.1", help="UDP bind address (default: 127.0.0.1).")
    parser.add_argument("--duration", type=float, default=20.0, help="Capture/simulation duration in seconds.")
    parser.add_argument("--rate-hz", type=float, default=20.0, help="Sample rate in Hz for --simulate.")
    parser.add_argument("--out", type=Path, default=Path("demo_output"), help="Output directory for logs and report.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    spec = ToleranceSpec()
    if args.simulate:
        frames = list(SyntheticFlightSource(duration_s=args.duration, rate_hz=args.rate_hz).stream())
    else:
        frames = UdpTelemetrySource(host=args.udp_host, port=args.udp_port).capture(duration_s=args.duration)

    if not frames:
        print("No telemetry frames captured.")
        return 1

    metrics = evaluate_step_response(frames, spec)
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(frames, args.out / "telemetry.csv")
    write_jsonl(frames, args.out / "telemetry.jsonl")
    write_html_report(frames, metrics, spec, args.out / "report.html")
    (args.out / "metrics.json").write_text(json.dumps(metrics.to_dict(), indent=2), encoding="utf-8")

    print(json.dumps(metrics.to_dict(), indent=2))
    return 0 if metrics.passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
