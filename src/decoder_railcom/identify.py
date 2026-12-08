"""What the quick start learns from the decoder before a run: its
address checked against CV1 (or CV17 and CV18), CV7 and CV8 for the
log, CV28 for the facts some scenarios need, and the DCC-A decoder ID
from a LOGON_ENABLE, so a run needs no profile.

The reads are the scenario `scenarios/rcn-225/identity/identify.json`,
run by the ordinary runner like any other, so that the catalogue
shows exactly what the quick start sends. This module turns the
values it captures into an Identity, and waits for the decoder to
come back after the scenario's power cut. Nothing is written.
"""

from __future__ import annotations

import io
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from decoder_railcom import config
from decoder_railcom.clock import clock_of
from decoder_railcom.dcc import hex_text
from decoder_railcom.drivers import Controller, WireLog
from decoder_railcom.runner import ERROR, Reporter, Stream, run_scenario
from decoder_railcom.scenario import RunParams, load

ROOT = Path(__file__).resolve().parents[2]
IDENTIFY = ROOT / "scenarios" / "rcn-225" / "identity" / "identify.json"
# How long to wait for the first reply after the scenario's power cut
# brought the track back.
RESTART_WAIT_S = 10.0


class IdentifyError(Exception):
    pass


@dataclass
class Identity:
    address: int
    cv1: int | None = None
    cv17: int | None = None
    cv18: int | None = None
    cv7: int | None = None
    cv8: int | None = None
    cv28: int | None = None
    maker_id: int | None = None  # DCC-A manufacturer id, 12 bits
    uid: int | None = None  # DCC-A unique id, 32 bits
    notes: list[str] = field(default_factory=list)
    # The step and cutout lines of the identify scenario, for the log
    # once the quick start has opened it.
    log_lines: list[str] = field(default_factory=list)

    @property
    def did(self) -> str | None:
        """maker:uid in hex, as the runner's --did takes it."""
        if self.maker_id is None or self.uid is None:
            return None
        return f"{self.maker_id:03X}:{self.uid:08X}"

    @property
    def facts(self) -> dict[str, Any]:
        """The profile facts CV28 settles (config.FACT_TYPES)."""
        if self.cv28 is None:
            return {}
        return {
            "cv28_bit2": bool(self.cv28 & 4),
            "cv28_bit3": bool(self.cv28 & 8),
            "cv28_bit4": bool(self.cv28 & 16),
        }

    def lines(self) -> list[str]:
        """What was learned, one line each, for the console and log."""

        def cv(n: int, v: int | None) -> str:
            return f"CV{n} {v}" if v is not None else f"CV{n} no answer"

        out = [f"decoder at address {self.address}"]
        if self.address < 128:
            out.append("  " + cv(1, self.cv1))
        else:
            out.append("  " + cv(17, self.cv17) + ", " + cv(18, self.cv18))
        out.append(
            "  " + cv(8, self.cv8) + " (maker), " + cv(7, self.cv7) + " (version)"
        )
        bits = "" if self.cv28 is None else f" (0x{self.cv28:02X})"
        out.append("  " + cv(28, self.cv28) + bits)
        if self.did is not None:
            out.append(f"  DCC-A id {self.did} (maker id and unique id, hex)")
        else:
            out.append(
                "  no ID15 reply to a LOGON_ENABLE: DCC-A scenarios will not run"
            )
        out += ["  " + n for n in self.notes]
        return out


def _value(captured: dict[str, str], name: str) -> int | None:
    text = captured.get(name)
    return None if text is None else int(text, 16)


def identify(
    ctl: Controller,
    address: int,
    retry: config.Retry | None = None,
    power_up_s: float = 0.0,
    wire: WireLog | None = None,
    seed: int | None = None,
) -> Identity:
    """Learn the decoder at `address` by running the identify scenario.
    Raises IdentifyError when the CV8 read draws nothing at all, since
    then nothing else can be checked: wrong address, RailCom off, or
    no decoder on the track. A Ctrl-C raises runner.Interrupted.
    `power_up_s` is the wait after the scenario's power cut; `wire`,
    when given, gets the step notes. The station and session IDs come
    from `seed`, so that a replay sends the same packets; they are
    drawn apart from the suite's, which uses the seed itself."""
    sc = load(IDENTIFY)
    ids = random.Random(None if seed is None else seed + 1)
    zid, zid2 = ids.sample(range(1, 0xFFFF), 2)
    params = RunParams(address, zid, zid2, ids.randrange(0, 0xF8))
    buffer = io.StringIO()
    report = Reporter(False, buffer)
    report.wire = wire
    results = run_scenario(ctl, sc, params, {}, retry, report, power_up_s)
    first = results[0]
    if first.verdict == ERROR:
        raise IdentifyError(
            f"station fault before the decoder was identified: {first.detail}"
        )
    captured: dict[str, str] = {}
    for res in results:
        captured.update(res.captured)
    ident = Identity(address, log_lines=buffer.getvalue().splitlines())
    ident.cv8 = _value(captured, "C8")
    if ident.cv8 is None:
        raise IdentifyError(
            f"no reply to a CV8 read at address {address}: check the address "
            "(--address), that RailCom is on (CV29 bit 3), and the track"
        )
    ident.cv7 = _value(captured, "C7")
    ident.cv1 = _value(captured, "C1")
    ident.cv17 = _value(captured, "C17")
    ident.cv18 = _value(captured, "C18")
    ident.cv28 = _value(captured, "C28")
    if "DID" in captured:
        maker, uid = captured["DID"].split(":")
        ident.maker_id, ident.uid = int(maker, 16), int(uid, 16)
    if address < 128:
        if ident.cv1 is not None and ident.cv1 != address:
            ident.notes.append(
                f"CV1 is {ident.cv1}, not {address}: the decoder answered at "
                f"{address}, so the run goes on at {address}"
            )
    elif ident.cv17 is not None and ident.cv18 is not None:
        stored = ((ident.cv17 & 0x3F) << 8) | ident.cv18
        if stored != address:
            ident.notes.append(
                f"CV17/CV18 hold {stored}, not {address}; the run goes on at {address}"
            )
    # The scenario's last step cut the track power, so that the
    # decoder starts afresh after the LOGON_ENABLE; the first scenario
    # must not run into a decoder that is still starting.
    if not wait_for_decoder(ctl, address):
        ident.notes.append(
            f"no reply within {RESTART_WAIT_S:.0f} s of the track coming back; "
            "the first scenarios may see a silent decoder"
        )
    return ident


def wait_for_decoder(ctl: Controller, address: int) -> bool:
    """Send speed packets to the address until a cutout carries bytes
    again, or RESTART_WAIT_S passes: a decoder takes a moment to start
    after power-up, and the first scenario must not run into that."""
    speed = bytes([0x3F, 0x80])  # speed 0, forward
    if address < 128:
        packet = bytes([address]) + speed
    else:
        packet = bytes([0xC0 | (address >> 8), address & 0xFF]) + speed
    clock = clock_of(ctl)
    end = clock.monotonic() + RESTART_WAIT_S
    while clock.monotonic() < end:
        stream = Stream(ctl, ctl.mark())
        ctl.send(packet, 1)
        if not stream.find_sent(packet):
            raise IdentifyError(
                f"{hex_text(packet)} never appeared in the cutout stream"
            )
        own = stream.next(0)
        if own is not None and not own.silent:
            return True
        clock.sleep(0.1)
    return False
