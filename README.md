# SimConnect & UDP Flight Telemetry Logger

A lightweight, zero-dependency Python toolkit and Air Manager Lua instrument example for recording real-time flight simulator telemetry over UDP (compatible with SimConnect, FSUIPC, Prepar3D, MSFS, and X-Plane bridges), evaluating closed-loop flight-envelope step responses, and generating standalone HTML/SVG flight-test reports.

Built cleanly from scratch as a public open-source reference project (MIT License).

## Key Features

- **Real-Time UDP Ingestion (`--udp-port`)**: Captures JSON or CSV telemetry frames at 10 to 100 Hz with monotonic timestamps and logs them to CSV and JSONL.
- **Offline Synthetic Flight Test Mode (`--simulate`)**: Runs a built-in second-order pitch and airspeed step-response dynamics model so you can test the entire logging, metric analysis, and plotting pipeline with zero simulator dependencies.
- **Envelope & Control-Response Metrics**: Computes steady-state error, peak overshoot (%), settling time (2% band), RMS tracking error, and configurable pass/fail tolerance checks.
- **Zero-Dependency HTML/SVG Report**: Generates a dark-HUD interactive engineering report with embedded SVG time-series plots and pass/fail tolerance bands.
- **Cross-Platform Air Manager Lua Demo**: Includes a clean `examples/air_manager_lua/ias_tape_demo/logic.lua` gauge script subscribing to both SimConnect (`fsx_variable_subscribe`) and X-Plane (`xpl_dataref_subscribe`) datarefs.

## Quickstart

Requires Python 3.10+ (standard library only, no external packages required).

```bash
# Run a 20-second synthetic pitch & airspeed step-response test and build the HTML report
PYTHONPATH=src python -m sim_telemetry --simulate --duration 20 --rate-hz 20 --out demo_output

# Listen for live UDP JSON telemetry packets from a SimConnect / FSUIPC / X-Plane bridge
PYTHONPATH=src python -m sim_telemetry --udp-host 127.0.0.1 --udp-port 49005 --duration 60 --out live_capture

# Run the unit test suite
PYTHONPATH=src python -m unittest discover -s tests -v
```

## UDP Packet Format (JSON)

Send newline-delimited UTF-8 JSON datagrams to the configured UDP port:

```json
{
  "timestamp_s": 1.25,
  "ias_kt": 102.4,
  "altitude_ft": 3510.2,
  "pitch_deg": 4.8,
  "bank_deg": -0.3,
  "heading_deg": 270.1,
  "vs_fpm": 420.0,
  "rpm": 2350.0,
  "throttle_pct": 78.0,
  "elevator_pct": 12.5,
  "aileron_pct": 0.0
}
```

## Project Layout

```text
simconnect-telemetry-logger/
  src/sim_telemetry/
    models.py       # TelemetryFrame and ToleranceSpec dataclasses
    sources.py      # Non-blocking UDP listener + synthetic step-response source
    analyzer.py     # Overshoot, settling time, RMS error, pass/fail evaluator
    report.py       # CSV, JSONL, and standalone SVG/HTML flight-test report writer
    cli.py          # Command-line entrypoint
  examples/air_manager_lua/ias_tape_demo/
    logic.lua       # Multi-sim (MSFS/Prepar3D/X-Plane) Air Manager Lua demo gauge
  tests/
    test_telemetry.py
```

## Author & Contact

**Usman Ahsan** | Electrical & Flight Simulation Software/Hardware Engineer (Islamabad, Pakistan, UTC+5)
- Portfolio: https://usman.apexitsolutions.co/flight-sim-engineer/
- LinkedIn: https://www.linkedin.com/in/usman-ahsan-600130287/
- License: MIT
