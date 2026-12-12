"""Unit tests for sim_telemetry ingestion, metrics, and report generation."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from sim_telemetry.analyzer import evaluate_step_response
from sim_telemetry.cli import main
from sim_telemetry.models import ToleranceSpec
from sim_telemetry.report import write_csv, write_html_report, write_jsonl
from sim_telemetry.sources import SyntheticFlightSource, UdpTelemetrySource


class TelemetryPipelineTests(unittest.TestCase):
    def test_synthetic_step_response_passes_nominal_spec(self) -> None:
        frames = list(SyntheticFlightSource(duration_s=20.0, rate_hz=20.0).stream())
        self.assertEqual(len(frames), 401)
        metrics = evaluate_step_response(frames, ToleranceSpec())
        self.assertTrue(metrics.passed, f"Unexpected failures: {metrics.failures}")
        self.assertLess(abs(metrics.ias_steady_error_kt), 1.0)
        self.assertLess(abs(metrics.pitch_steady_error_deg), 0.5)
        self.assertLess(metrics.pitch_overshoot_pct, 15.0)

    def test_udp_json_and_csv_packet_parsing(self) -> None:
        raw_json = json.dumps(
            {
                "timestamp_s": 3.5,
                "ias_kt": 104.2,
                "altitude_ft": 4000.0,
                "pitch_deg": 4.9,
                "bank_deg": -0.4,
                "heading_deg": 180.0,
            }
        ).encode("utf-8")
        frame_json = UdpTelemetrySource.parse_packet(raw_json, fallback_t=0.0)
        self.assertAlmostEqual(frame_json.ias_kt, 104.2)

        raw_csv = b"4.0,105.0,4020.0,5.0,0.1,181.0,350.0"
        frame_csv = UdpTelemetrySource.parse_packet(raw_csv, fallback_t=0.0)
        self.assertAlmostEqual(frame_csv.vs_fpm, 350.0)

    def test_cli_and_report_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            rc = main(["--simulate", "--duration", "12", "--rate-hz", "10", "--out", str(out)])
            self.assertEqual(rc, 0)
            self.assertTrue((out / "telemetry.csv").exists())
            self.assertTrue((out / "telemetry.jsonl").exists())
            self.assertTrue((out / "metrics.json").exists())
            report_text = (out / "report.html").read_text(encoding="utf-8")
            self.assertIn("PASS: WITHIN TOLERANCE", report_text)
            self.assertIn("<svg", report_text)


if __name__ == "__main__":
    unittest.main()
