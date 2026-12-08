#!/usr/bin/env python3
"""Run the decoder RailCom scenarios on a ZIMO KLUG or a test station.

    python3 run_scenarios.py                 every scenario
    python3 run_scenarios.py pom-read        one scenario by name
    python3 run_scenarios.py rcn-218/logon   one area
    python3 run_scenarios.py --address 1234  a decoder at another address
    python3 run_scenarios.py --port /dev/ttyACM0
    python3 run_scenarios.py --station 192.168.1.50   a test station

The KLUG is found by its USB id. --station names a test station that
speaks docs/test-station-protocol.md over TCP instead: HOST or
HOST:PORT (2561 by default), or replay:<run>/wire.log to play a run
back. The decoder is expected at address 3
unless --address says otherwise. The script checks the address, reads
the identity CVs and the DCC-A id, then runs the scenarios and prints
one line per scenario. The full log, results.json, vectors.jsonl and
wire.log go to runs/<date-time>-<maker>-<model>/; runs/latest.txt names the
newest run. Ctrl-C ends the current step, runs the restores of the
scenario and leaves the log complete; a KLUG then switches the track
off, a test station goes back to the idle packet with the track on.
"""

import sys
from pathlib import Path

if sys.version_info < (3, 12):  # noqa: UP036  (the guard is the point)
    sys.exit(f"Python 3.12 or newer is needed; this is {sys.version.split()[0]}")

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from decoder_railcom.quickstart import main

if __name__ == "__main__":
    sys.exit(main())
