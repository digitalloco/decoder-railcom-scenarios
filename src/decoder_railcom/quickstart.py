"""The zero-argument front end behind run_scenarios.py: find the KLUG,
learn the decoder, run the scenarios, print one line per scenario
and a summary by area. Everything else is in the log.

The front end has three options and takes scenario names, so that
the first run needs nothing but the hardware. A reader who wants
another command station, a decoder profile with more facts, or the
step-by-step console output uses the `decoder-railcom` command
(`docs/running.md`).
"""

from __future__ import annotations

import argparse
import datetime
import glob
import io
import json
import random
import re
import signal
import sys
import threading
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

from decoder_railcom import config
from decoder_railcom.drivers import Controller, WireLog, open_controller
from decoder_railcom.drivers.base import ControllerError
from decoder_railcom.drivers.test_station import REPLAY
from decoder_railcom.drivers.zimo_klug import ZimoKlug
from decoder_railcom.identify import IdentifyError, identify
from decoder_railcom.runner import (
    FAIL,
    NOT_RUN,
    Interrupted,
    Reporter,
    StepResult,
    describe,
    in_order,
    new_run_dir,
    recorded_settings,
    run_suite,
    scenario_files,
    settings_note,
    version,
)
from decoder_railcom.scenario import AREAS, Scenario, ScenarioError, load

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "runs"
KLUG_USB = (0x1FC9, 0x81C1)  # the KLUG's USB vendor and product id
# Device names a KLUG may get, by operating system, when pyserial is
# not there to ask for the USB id.
PORT_GLOBS = ("/dev/ttyACM*", "/dev/cu.usbmodem*")
# Values a profile would give; these defaults let a first run go
# without one. CV105 is user identification 1 (RCN-225), which may
# hold any value, so pom-write-benign writes it and puts it back.
DEFAULT_BENIGN_CV = 105
DEFAULT_EMPTY_ADDRESS = 99
DEFAULT_LONG_ADDRESS = 1234
# The TCP port of a test station (docs/test-station-protocol.md).
STATION_PORT = 2561
VERDICTS = ("PASS", "FAIL", "DEVIATION", "ABSENT", "NO_REPLY", "NOT_RUN", "ERROR")


def find_port(given: str | None) -> str:
    """The KLUG's serial device: the one given, else the one port with
    the KLUG's USB id, else the one port that looks like a USB modem."""
    if given is not None:
        return given
    found: list[str] = []
    try:
        from serial.tools import list_ports

        found = [p.device for p in list_ports.comports() if (p.vid, p.pid) == KLUG_USB]
    except ImportError:
        for pattern in PORT_GLOBS:
            found += sorted(glob.glob(pattern))
    if len(found) == 1:
        return found[0]
    if not found:
        raise ControllerError(
            "no KLUG found: plug it in, or name its serial port with --port "
            "(Linux /dev/ttyACM0, macOS /dev/cu.usbmodem..., Windows COM3)"
        )
    raise ControllerError(
        f"several ports look like a KLUG, pick one with --port: {found}"
    )


def keep_wire(held: io.StringIO) -> None:
    """A run that ends before its folder exists still leaves its wire
    log, which is most needed then, in runs/<date-time>-not-run/."""
    stamp = datetime.datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
    folder = RUNS / f"{stamp}-not-run"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "wire.log").write_text(held.getvalue())
    print(f"wire log: {folder / 'wire.log'}", file=sys.stderr)


def station_address(text: str) -> tuple[str, str]:
    """--station as (host, port): HOST alone takes STATION_PORT, and a
    replay keeps the whole text."""
    if text.startswith(REPLAY):
        return text, str(STATION_PORT)
    host, _, port = text.rpartition(":")
    if not host or not port.isdigit():
        return text, str(STATION_PORT)
    return host, port


def select(names: list[str]) -> list[Scenario]:
    """The scenarios asked for: none means all; a name is a scenario,
    `rcn-218/logon` or `logon` an area, `rcn-218` a standard, and a
    path a file or folder."""
    folder = ROOT / "scenarios"
    if not names:
        return [load(p) for p in scenario_files([folder])]
    out: list[Scenario] = []
    for name in names:
        matches: list[Path] = []
        if Path(name).exists():
            matches = scenario_files([Path(name)])
        elif name in AREAS or (folder / name).is_dir():
            matches = scenario_files([folder / name])
        else:
            matches = sorted(folder.glob(f"*/{name}/*.json"))
            matches += sorted(folder.glob(f"*/*/{name}.json"))
        if not matches:
            raise ScenarioError(f"no scenario, area or standard named {name!r}")
        out += [load(p) for p in matches]
    return out


def order_slow(
    scenarios: list[Scenario], include: bool
) -> tuple[list[Scenario], list[Scenario]]:
    """The scenarios to run, slow ones last so the fast results come
    first, and the slow ones left out when `include` is false."""
    fast = [sc for sc in scenarios if not sc.slow]
    slow = [sc for sc in scenarios if sc.slow]
    if include:
        return fast + slow, []
    return fast, slow


def counts_line(results: list[StepResult]) -> str:
    """`PASS 5 FAIL 1 ...` in verdict order, zero counts left out."""
    counts: dict[str, int] = {}
    for r in results:
        counts[r.verdict] = counts.get(r.verdict, 0) + 1
    return " ".join(f"{v} {counts[v]}" for v in VERDICTS if v in counts)


# What a scenario needs from the decoder profile, in plain words, by the
# profile key the recorded reason names.
PROFILE_NEEDS = {
    "missing_cv": "the number of a CV the decoder does not have",
    "empty_address": "an address no decoder on the track uses",
    "long_address": "a long address no decoder on the track uses",
    "benign_cv": "the number of a CV that is safe to write",
}
_NEEDS = re.compile(r"needs (\w+) in the decoder profile")


def plain_reason(detail: str) -> str:
    """The recorded reason a scenario did not run, reworded for the
    console when it is a value the decoder profile must give: the
    plain need, then the key to set in decoder-railcom.toml. Any other
    reason is returned as it is."""
    m = _NEEDS.search(detail)
    if m is None or m.group(1) not in PROFILE_NEEDS:
        return detail
    key = m.group(1)
    return f"needs {PROFILE_NEEDS[key]} ({key} in decoder-railcom.toml)"


# One line for a first-time reader; the full table is docs/verdicts.md.
VERDICT_KEY = (
    "verdicts: FAIL counts against the decoder; DEVIATION differs from a "
    '"should"; ABSENT is an optional feature not offered; NO_REPLY is a '
    "silent window; NOT_RUN is a step skipped because an earlier one did "
    "not pass, or because the run lacks a value the scenario needs"
)

# Printed at the start and the end of every run, and written to the log.
DISCLAIMER = (
    "note: these scenarios are in development and are not approved by "
    "RailCommunity. A FAIL does not show that the decoder breaks the "
    "standard: the cause may be an error in the scenario, a misreading of "
    "the standard, or a harness fault. Each FAIL is a point to check."
)


class QuietReporter(Reporter):
    """Steps and cutouts go to the log; the console gets one line per
    scenario, started when the scenario starts so that a long one is
    not a silent console, and finished with its counts and the first
    mandatory failure's step name. On a terminal the line shows the
    step reached and the seconds elapsed while the scenario runs, as a
    bar of the steps done and the seconds elapsed, so that a step waiting
    on a long cutout window (dyn-variables waits for 5,000 cutouts per
    step) does not look like a hang."""

    TICK_S = 1.0
    BAR = 16  # characters inside the progress bar

    def __init__(self, log: Any, live: bool | None = None) -> None:
        super().__init__(console=False, log=log)
        self.live = sys.stdout.isatty() if live is None else live
        self.prefix = ""
        self.total = 0
        self.done = 0
        self.within = 0.0  # fraction of the current step's window
        self.width = 0
        self.started = 0.0
        self.stop = threading.Event()
        self.ticker: threading.Thread | None = None

    def scenario_start(self, sc: Scenario) -> None:
        self.prefix = f"{sc.standard}/{sc.area:10} {sc.name:34} "
        self.total = len(sc.steps)
        self.done = 0
        self.within = 0.0
        self.width = len(self.prefix) + 24
        self.started = time.monotonic()
        print(self.prefix, end="", flush=True)
        if self.live:
            self.stop.clear()
            self.ticker = threading.Thread(target=self._tick, daemon=True)
            self.ticker.start()

    def step(self, res: StepResult) -> None:
        super().step(res)
        self.done += 1
        self.within = 0.0

    def progress(self, done: int, want: int) -> None:
        self.within = done / want if want else 0.0

    def scenario_done(self, sc: Scenario, results: list[StepResult]) -> None:
        if self.ticker is not None:
            self.stop.set()
            self.ticker.join()
            self.ticker = None
        line = counts_line(results)
        failed = [
            r for r in results if r.verdict == FAIL and r.step.level == "mandatory"
        ]
        if failed:
            line += f"  <- {failed[0].step.name}"
        elif results and all(r.verdict == NOT_RUN for r in results):
            # A scenario that did not run at all says why on its line, so
            # that a first reader need not open the log to find out.
            line += f"  <- {plain_reason(results[0].detail)}"
        if self.live:
            # Overwrite the progress text; pad in case it was longer.
            print("\r" + (self.prefix + line).ljust(self.width), flush=True)
        else:
            print(line, flush=True)

    def _tick(self) -> None:
        while not self.stop.wait(self.TICK_S):
            elapsed = time.monotonic() - self.started
            # A bar of the steps done, with the current step's window
            # counted as a fraction, then the time.
            full = int(self.BAR * (self.done + self.within) / max(self.total, 1))
            full = min(full, self.BAR)
            text = f"<{'*' * full}{'-' * (self.BAR - full)}> {elapsed:.0f} s"
            self.width = max(self.width, len(self.prefix) + len(text))
            print("\r" + (self.prefix + text).ljust(self.width), end="", flush=True)


def _cutout_lines(st: dict[str, Any], decoder: str) -> list[str]:
    """Every cutout in a failed step's window, decoded, with the packet
    it followed; after six, a count."""
    cutouts = st.get("cutouts", [])
    if not cutouts:
        return ["    saw: no cutout to the address in the window"]
    lines = [f"    saw: {len(cutouts)} cutouts in the window, none matched:"]
    for n, c in enumerate(cutouts[:6], 1):
        ch1, ch2 = bytes.fromhex(c["ch1"]), bytes.fromhex(c["ch2"])
        words = describe(ch1, ch2, decoder)
        raw = f"ch1 {c['ch1'] or '-'} ch2 {c['ch2'] or '-'}"
        lines.append(f"      {n:2} after {c['packet']:12} {raw:26} {words}")
    if len(cutouts) > 6:
        lines.append(f"      and {len(cutouts) - 6} more, all in log.txt")
    return lines


# Distinct details shown per invariant rule in the summary; the rest are
# counted, so a decoder that breaks one rule with many values stays short.
INVARIANT_DETAILS = 3


def summary_lines(run: dict[str, Any]) -> list[str]:
    """The end-of-run summary for the console: per area the verdict
    counts, the invariant findings by rule, every mandatory failure
    with the clauses it cites, the packet sent, the pattern expected
    and every cutout seen, and the mandatory steps that drew no reply.
    Failures of one scenario on the same clauses are one group: the
    first three are shown and the rest counted, so a sweep over many
    values stays short. Nothing here is specific to one scenario."""
    by_area: dict[str, dict[str, int]] = {}
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    decoders: dict[str, str] = {}
    silent: list[str] = []
    invariants: dict[str, dict[str, Any]] = {}
    same: dict[tuple[str, str], list[str]] = {}
    for sc in run["scenarios"]:
        area = f"{sc['standard']}/{sc['area']}"
        decoders[sc["name"]] = sc.get("decoder", "vehicle")
        row = by_area.setdefault(area, {})
        for st in sc["steps"]:
            row[st["verdict"]] = row.get(st["verdict"], 0) + 1
            for n, attempt in enumerate((st, *st.get("retries", []))):
                for f in attempt.get("invariants", []):
                    if f.get("advisory"):
                        continue
                    inv = invariants.setdefault(
                        f["rule"],
                        {"cutouts": set(), "details": [], "first": sc["name"]},
                    )
                    # One cutout can break a rule more than once (two
                    # reserved DYN subindexes in one reply), so the count
                    # is of distinct cutouts, and every distinct detail
                    # is kept, not only the first.
                    inv["cutouts"].add((sc["name"], st["id"], n, f.get("cutout")))
                    if f["detail"] not in inv["details"]:
                        inv["details"].append(f["detail"])
            if st["level"] != "mandatory":
                continue
            if st["verdict"] == FAIL:
                cites = ";".join(f"{c['document']} {c['clause']}" for c in st["cites"])
                groups.setdefault((sc["name"], cites), []).append(st)
                key = (st.get("sent") or "", st.get("detail") or "")
                same.setdefault(key, []).append(f"{sc['name']}: {st['id']}")
            elif st["verdict"] == "NO_REPLY":
                silent.append(f"{sc['name']}: {st['name']}  [{st['id']}]")
    head = f"{'area':20}" + "".join(f"{v[:9]:>10}" for v in VERDICTS)
    lines = ["", head]
    total: dict[str, int] = {}
    for area, row in by_area.items():
        lines.append(f"{area:20}" + "".join(f"{row.get(v, 0):10}" for v in VERDICTS))
        for v in VERDICTS:
            total[v] = total.get(v, 0) + row.get(v, 0)
    lines.append(f"{'all':20}" + "".join(f"{total.get(v, 0):10}" for v in VERDICTS))
    if invariants:
        lines += [
            "",
            "invariant findings (a rule every cutout must keep, docs/verdicts.md):",
        ]
        for rule, inv in invariants.items():
            details = inv["details"][:INVARIANT_DETAILS]
            more = len(inv["details"]) - len(details)
            if more:
                details.append(f"{more} more")
            lines.append(
                f"  {rule}: {'; '.join(details)}: {len(inv['cutouts'])} cutouts, "
                f"first in {inv['first']}"
            )
    failures: list[str] = []
    for (name, _), steps in groups.items():
        for st in steps[:3]:
            failures.append(f"{name}: {st['name']}  [{st['id']}]")
            failures.extend(
                f"    cites: {cite['document']} {cite['clause']}: {cite['item']}"
                for cite in st["cites"]
            )
            failures.append(f"    sent: {st.get('sent') or '-'}")
            expect = st["expect"]
            # An empty pattern is an expectation of silence on that channel.
            want = ", ".join(
                f"{ch} {expect[ch] or 'silent'}"
                for ch in ("ch1", "ch2", "bundled")
                if expect[ch] is not None
            )
            failures.append(f"    pattern: {want or '-'}")
            failures += _cutout_lines(st, decoders[name])
            others = [
                o
                for o in same.get((st.get("sent") or "", st.get("detail") or ""), [])
                if not o.startswith(name + ":")
            ]
            if others:
                failures.append(
                    f"    the same packet drew the same reply in: {', '.join(others)}"
                )
            failures.append("")
        if len(steps) > 3:
            rest = len(steps) - 3
            failures.append(
                f"{name}: {rest} more step{'s' if rest > 1 else ''} failed on the same "
                f"clauses, {steps[3]['id']} to {steps[-1]['id']}; every step is in log.txt"
            )
            failures.append("")
    if failures:
        n_fail = total.get(FAIL, 0)
        lines += [
            "",
            f"mandatory failures: {n_fail} steps in {len(groups)} groups",
            *failures[:-1],
        ]
    else:
        lines += ["", "no mandatory failure"]
    if silent:
        lines += ["", "silent where a reply is mandatory (NO_REPLY):"] + [
            "  " + t for t in silent
        ]
    if run.get("interrupted"):
        lines.append(f"interrupted during {run['interrupted']}: the run is partial")
    return lines


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="run_scenarios.py",
        description=(
            "Run the decoder RailCom scenarios on a ZIMO KLUG, or on a test "
            "station that speaks docs/test-station-protocol.md (--station)."
        ),
    )
    p.add_argument(
        "names", nargs="*", help="scenario, area or standard names; none means all"
    )
    p.add_argument(
        "--address", type=int, default=None, help="the decoder's address (default 3)"
    )
    p.add_argument(
        "--port",
        default=None,
        help="the KLUG's serial device (default: found by USB id)",
    )
    p.add_argument(
        "--station",
        default=None,
        help=(
            "a test station instead of a KLUG: HOST or HOST:PORT "
            f"(default port {STATION_PORT}) over TCP, or replay:<run>/wire.log"
        ),
    )
    p.add_argument(
        "--slow",
        action="store_true",
        help="include the scenarios marked slow (several minutes each), last",
    )
    p.add_argument(
        "--seed",
        type=lambda x: int(x, 16),
        default=None,
        help="hex seed for the station and session IDs (default: random)",
    )
    a = p.parse_args(argv)
    # Ctrl-C must reach the run as KeyboardInterrupt even when the
    # script was started with the signal ignored (a shell's & does).
    signal.signal(signal.SIGINT, signal.default_int_handler)

    try:
        scenarios = select(a.names)
    except ScenarioError as e:
        print(f"invalid: {e}", file=sys.stderr)
        return 2
    scenarios, left_out = order_slow(scenarios, a.slow or bool(a.names))
    # A decoder-railcom.toml with one decoder profile is used; with
    # several, or none, the defaults are, since the front end has no
    # --decoder option (the decoder-railcom command has).
    try:
        cfg = config.load(config.default_path(None), None)
    except config.ConfigError as e:
        print(f"decoder-railcom.toml not used: {e}", file=sys.stderr)
        cfg = config.load(None, None)
    dec = cfg.decoder
    address = a.address or dec.address
    dec = replace(
        dec,
        address=address,
        benign_cv=dec.benign_cv or DEFAULT_BENIGN_CV,
        empty_address=dec.empty_address or DEFAULT_EMPTY_ADDRESS,
        long_address=dec.long_address or DEFAULT_LONG_ADDRESS,
    )
    # Every line to and from a test station goes to wire.log. The run
    # folder is named from the identity the decoder reports, so the log
    # is held in memory until the folder exists.
    held = io.StringIO()
    wire = WireLog(held)
    wire.note(f"harness {version()}")
    retry = cfg.retry
    seed = a.seed if a.seed is not None else random.randrange(1, 1 << 32)
    if a.station is not None:
        try:
            recorded = recorded_settings(a.station)
            if recorded is not None:
                # A replay runs what the recording ran, as it was given.
                dec, retry, seed = recorded.dec, recorded.retry, recorded.seed
                address = dec.address
                everything = select([])
                scenarios = in_order(everything, recorded.names)
        except (OSError, ValueError, ScenarioError) as e:
            print(f"replay: {e}", file=sys.stderr)
            return 2
    wire.note(settings_note(dec, retry, seed, [sc.name for sc in scenarios]))
    print(f"decoder-railcom {version()}, {datetime.datetime.now():%Y-%m-%d %H:%M}")
    speed = int(dec.speed.split()[1], 16) & 0x7F
    ctl: Controller
    if a.station is not None:
        host, port_text = station_address(a.station)
        wire.note(f"controller test-station {host} {port_text}")
        try:
            ctl = open_controller(
                "test-station", host, int(port_text), (address, speed), wire
            )
        except ControllerError as e:
            print(f"cannot use the test station at {a.station}: {e}", file=sys.stderr)
            keep_wire(held)
            return 2
        info = ctl.describe()
        print(f"{info['name']} {info['fw']} at {a.station}, track on")
    else:
        try:
            port = find_port(a.port)
        except ControllerError as e:
            print(e, file=sys.stderr)
            return 2
        try:
            klug = ZimoKlug(port, drive=(address, speed))
        except (OSError, ControllerError) as e:
            print(f"cannot open the KLUG at {port}: {e}", file=sys.stderr)
            return 2
        print(f"{klug.build} at {port}, track on")
        ctl = klug
    try:
        ident = identify(ctl, address, retry, dec.power_up_s, wire, seed)
    except (IdentifyError, ControllerError) as e:
        ctl.close()
        print(e, file=sys.stderr)
        keep_wire(held)
        return 2
    except Interrupted:
        ctl.close()
        print("interrupted during identification", file=sys.stderr)
        keep_wire(held)
        return 130
    for text in ident.lines():
        print(text)
    # The identify scenario has run; it is not run again in the suite.
    scenarios = [sc for sc in scenarios if sc.name != "identify"]
    if dec.maker == "unknown" and ident.cv8 is not None:
        dec = replace(dec, maker=f"maker{ident.cv8}")
    if dec.model == "unknown":
        dec = replace(dec, model="decoder")
    if dec.firmware == "unknown" and ident.cv7 is not None:
        dec = replace(dec, firmware=f"cv7-{ident.cv7}")
    dec = replace(dec, did=ident.did or dec.did, facts={**dec.facts, **ident.facts})

    # The decoder answered at a vehicle address, so the accessory
    # scenarios are not for it.
    skipped = [sc for sc in scenarios if sc.decoder != "vehicle"]
    scenarios = [sc for sc in scenarios if sc.decoder == "vehicle"]
    for sc in skipped:
        print(f"{sc.name} skipped: for {sc.decoder} decoders only")
    for sc in left_out:
        print(f"{sc.name} left out: slow; add --slow, or name it, to run it")
    run_dir = new_run_dir(RUNS, dec)
    print(f"\nlog: {run_dir / 'log.txt'}")
    print(f"{len(scenarios)} scenarios; Ctrl-C stops after the current step")
    print("\n" + VERDICT_KEY)
    print(DISCLAIMER + "\n")
    with (
        open(run_dir / "log.txt", "w") as log,
        open(run_dir / "wire.log", "w") as wire_file,
    ):
        wire_file.write(held.getvalue())
        wire.out = wire_file
        report = QuietReporter(log)
        report.wire = wire
        report._log(f"decoder-railcom {version()}")
        report._log(DISCLAIMER)
        for text in ident.lines():
            report._log(text)
        report._log("\nidentify (run as identification, not again in the suite)")
        for text in ident.log_lines:
            report._log(text)
        status = run_suite(
            scenarios, ctl, dec, retry, "tentative", run_dir, seed, report
        )
        run = json.loads((run_dir / "results.json").read_text())
        for text in summary_lines(run):
            report.line(text)
        if isinstance(ctl, ZimoKlug) and ctl.late_lines:
            report.line(
                f"KLUG: {ctl.late_lines} reply lines came too late, each for an "
                "earlier packet, and were skipped (docs/reference/controllers.md)"
            )
        report.line(f"\nlog and results: {run_dir}")
        report.line("what the verdicts mean: docs/verdicts.md")
        report.line(DISCLAIMER)
    return status
