"""Run scenarios against a real decoder through a command station.

For each step: mark the controller's cutout stream, send the packet,
feed the speed packets its window needs (Feeder), read forward until
the packet's own cutout, take the cutouts after it to the same
address, expand the macros, match, check every cutout in
the window against the invariants, record. Writes a results JSON and
a vectors file per run (docs/reference/output-formats.md). The controller and
the decoder profile come from decoder-railcom.toml, overridden by the
options below.

usage: decoder-railcom [options] [scenarios/ | FILE.json ...]
       decoder-railcom --check scenarios/  (validate only, no bench)

A folder argument means every .json file under it; with no argument,
the scenarios/ folder of the current directory.
"""

from __future__ import annotations

import argparse
import datetime
import json
import random
import subprocess
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any, TextIO

from decoder_railcom import config
from decoder_railcom.clock import clock_of
from decoder_railcom.code import ACK_CODES, NACK_CODE, VALUE
from decoder_railcom.dcc import (
    address_bytes,
    address_of,
    hex_text,
    is_cv_read,
    is_cv_write,
    parse_hex,
)
from decoder_railcom.drivers import (
    DRIVERS,
    Controller,
    ControllerError,
    LinkLost,
    WireLog,
    open_controller,
)
from decoder_railcom.drivers.base import Cursor, Cutout
from decoder_railcom.drivers.wire import read_log
from decoder_railcom.invariants import Finding, check, packet_kind
from decoder_railcom.macros import (
    ACCESSORY_CH2_SYMBOLS,
    VEHICLE_CH2_SYMBOLS,
    compile_pattern,
)
from decoder_railcom.scenario import (
    DEFAULT_LAYER,
    FEATURES,
    LAYERS,
    NEEDS_DID,
    WEB_FEATURES,
    RunParams,
    Scenario,
    ScenarioError,
    Step,
    build_packet,
    load,
    substitute,
)

PASS, FAIL, DEVIATION, NO_REPLY = "PASS", "FAIL", "DEVIATION", "NO_REPLY"
# An optional feature the decoder did not offer: no fault (level optional).
ABSENT = "ABSENT"
# Not the decoder's verdicts: the controller refused the packet or never
# sent it, or an earlier step this one depends on did not pass.
ERROR, NOT_RUN = "ERROR", "NOT_RUN"

SEND_TIMEOUT_S = 3.0  # the packet must show in the stream by then
CUTOUT_TIMEOUT_S = 1.5  # plus this per cutout wanted
PER_CUTOUT_S = 0.3
# RCN-217 5.1.1 and 5.1.2: a decoder has 0.5 s to answer a CV read or
# write, and the station must keep addressing it meanwhile. A step that
# sent one and has no match yet is watched on until this long after its
# packet's cutout was seen, whatever its cutout_window.
REPLY_TIME_S = 0.5
# The runner sends the whole packet stream itself (Feeder, below): the
# station adds only idle packets when the host has nothing queued.
IDLE_PACKET = bytes([0xFF, 0x00])
# Speed packets the runner keeps ahead of the cutouts it has read.
FEED_AHEAD = 4
# Speed packets owed at a time while a CV read or write awaits its reply.
REPLY_BATCH = 4


@dataclass
class StepResult:
    step: Step
    verdict: str
    sent: bytes | None = None
    cutouts: list[Cutout] = field(default_factory=list)
    matched: Cutout | None = None
    detail: str = ""
    # Invariant findings: (position of the cutout in the window, from 1).
    findings: list[tuple[int, Finding]] = field(default_factory=list)
    # Whether the step expected the decoder to send something: only a
    # pass on such a step shows that the decoder has the feature.
    expects_reply: bool = False
    # For a retry: its number from 1 and the copies sent. A step's own
    # result has retry 0 and keeps its retries here; its verdict is
    # never changed by them.
    retry: int = 0
    repeat: int = 0
    retries: list[StepResult] = field(default_factory=list)
    # What the step's capture took, by $ name as hex text ({"C8": "91"}),
    # or {"DID": "091:0A1B2C3D"} for a did capture; empty otherwise.
    captured: dict[str, str] = field(default_factory=dict)

    def answer(self) -> StepResult | None:
        """The send whose reply passed: the step's own, else a retry."""
        if self.verdict == PASS:
            return self
        return next((r for r in self.retries if r.verdict == PASS), None)


def describe(ch1: bytes, ch2: bytes, decoder: str = "vehicle") -> str:
    """The datagrams in a cutout in plain words, from the 4/8 table and
    the datagram lengths (RCN-217 Tables 5 to 7): `ID 2 = 0x03`,
    `DYN 0 = 8`, `NACK x8`, `ID 13 bundled 0x...`. Only what the table
    says; nothing decoder-specific."""
    lengths = ACCESSORY_CH2_SYMBOLS if decoder == "accessory" else VEHICLE_CH2_SYMBOLS
    parts: list[str] = []
    # A bundled reply (ID 13 or 15, RCN-218 4) spans both channels.
    data = ch1 + ch2
    if len(data) == 8 and all(b in VALUE for b in data):
        n = 0
        for b in data:
            n = (n << 6) | VALUE[b]
        if n >> 44 in (13, 15):
            return f"ID {n >> 44} bundled 0x{n & 0xFFFFFFFFFFF:011X}"
    syms1 = [VALUE.get(b) for b in ch1]
    if len(ch1) == 2 and None not in syms1:
        v1, v2 = syms1[0] or 0, syms1[1] or 0
        parts.append(f"ID {v1 >> 2} = 0x{((v1 & 3) << 6) | v2:02X}")
    elif ch1:
        parts.append("ch1 " + _codes(ch1))
    i = 0
    run = 0
    while i < len(ch2):
        b = ch2[i]
        v = VALUE.get(b)
        if v is None:
            run += 1
            kind = (
                "ACK" if b in ACK_CODES else "NACK" if b == NACK_CODE else f"0x{b:02X}"
            )
            if i + 1 == len(ch2) or ch2[i + 1] != b:
                parts.append(kind if run == 1 else f"{kind} x{run}")
                run = 0
            i += 1
            continue
        ident = v >> 2
        length = lengths.get(ident)
        if length is None or i + length > len(ch2):
            parts.append("ch2 " + _codes(ch2[i:]))
            break
        bits = 0
        for sym in ch2[i : i + length]:
            bits = (bits << 6) | VALUE[sym]
        payload = length * 6 - 4  # the bits after the identifier
        if ident == 0:
            parts.append(f"ID 0 = 0x{bits & 0xFF:02X}")
        elif ident == 7 and decoder != "accessory":
            parts.append(f"DYN {bits & 0x3F} = {(bits >> 6) & 0xFF}")
        else:
            parts.append(
                f"ID {ident} = 0x{bits & ((1 << payload) - 1):0{(payload + 3) // 4}X}"
            )
        i += length
    return ", ".join(parts) if parts else "silent"


def _codes(data: bytes) -> str:
    return " ".join(
        "ACK" if b in ACK_CODES else "NACK" if b == NACK_CODE else f"{b:02X}"
        for b in data
    )


def bundle48(c: Cutout) -> int | None:
    """Eight data symbols over both channels (RCN-218 4) as 48 bits."""
    data = c.ch1 + c.ch2
    if len(data) != 8:
        return None
    n = 0
    for b in data:
        v = VALUE.get(b)
        if v is None:
            return None
        n = (n << 6) | v
    return n


def judge(
    step: Step, values: dict[str, str], window: list[Cutout], decoder: str
) -> StepResult:
    """The verdict for one step's window of cutouts."""
    exp = step.expect
    pats = {
        ch: compile_pattern(substitute(p, values), decoder)
        for ch, p in (("ch1", exp.ch1), ("ch2", exp.ch2), ("bundled", exp.bundled))
        if p is not None
    }

    def text(c: Cutout, ch: str) -> str:
        return hex_text(c.ch1 + c.ch2 if ch == "bundled" else getattr(c, ch))

    def fits(c: Cutout) -> bool:
        if not all(pat.fullmatch(text(c, ch)) for ch, pat in pats.items()):
            return False
        return exp.compare is None or compare_fits(c, exp.compare, values)

    wants_bytes = exp.compare is not None or not all(
        pat.fullmatch("") for pat in pats.values()
    )
    res = _judge(step, window, pats, fits, wants_bytes)
    res.expects_reply = wants_bytes
    return res


def _judge(
    step: Step,
    window: list[Cutout],
    pats: dict[str, Any],
    fits: Any,
    wants_bytes: bool,
) -> StepResult:
    if not window:
        return StepResult(step, NO_REPLY, cutouts=window, detail="no cutouts seen")
    if step.expect.match_all:
        bad = [c for c in window if not fits(c)]
        if not bad:
            return StepResult(step, PASS, cutouts=window, matched=window[-1])
        first_bad: Cutout | None = bad[0]
    else:
        for i, c in enumerate(window):
            if fits(c):
                # Cutouts after the match belong to the next step's window.
                return StepResult(step, PASS, cutouts=window[: i + 1], matched=c)
        first_bad = None
    if wants_bytes and all(c.silent for c in window):
        return StepResult(step, NO_REPLY, cutouts=window, detail="all cutouts silent")
    verdict = {"mandatory": FAIL, "advisory": DEVIATION, "optional": ABSENT}[step.level]
    seen = first_bad or next((c for c in window if not c.silent), window[0])
    detail = f"saw ch1={hex_text(seen.ch1) or '-'} ch2={hex_text(seen.ch2) or '-'}"
    return StepResult(step, verdict, cutouts=window, detail=detail)


def pom_value(ch2: bytes) -> int | None:
    """The value of the first ID 0 datagram in a vehicle channel 2,
    walking datagrams by length (RCN-217 Table 6), or None."""
    i = 0
    while i < len(ch2):
        v = VALUE.get(ch2[i])
        if v is None:
            i += 1  # ACK or NACK
            continue
        ident = v >> 2
        n = VEHICLE_CH2_SYMBOLS.get(ident)
        if n is None or i + n > len(ch2):
            return None
        if ident == 0:
            low = VALUE.get(ch2[i + 1])
            return None if low is None else ((v & 3) << 6) | low
        i += n
    return None


def xpom_value(ch2: bytes) -> bytes | None:
    """The four CV bytes of the first XPOM reply (ID 8 to 11, RCN-217
    5.6) in a vehicle channel 2, or None."""
    i = 0
    while i < len(ch2):
        v = VALUE.get(ch2[i])
        if v is None:
            i += 1  # ACK or NACK
            continue
        ident = v >> 2
        n = VEHICLE_CH2_SYMBOLS.get(ident)
        if n is None or i + n > len(ch2):
            return None
        if 8 <= ident <= 11:
            syms = [VALUE.get(b) for b in ch2[i : i + 6]]
            if any(s is None for s in syms):
                return None
            bits = 0
            for s in syms:
                bits = (bits << 6) | (s or 0)
            return (bits & 0xFFFFFFFF).to_bytes(4, "big")
        i += n
    return None


def state_value(c: Cutout) -> tuple[int, int] | None:
    """The changeflags and 12-bit changecount of an ID13 reply (RCN-218
    4.2), or None if the cutout holds no ID13."""
    n = bundle48(c)
    if n is None or n >> 44 != 13:
        return None
    return (n >> 36) & 0xFF, (n >> 24) & 0xFFF


def compare_fits(c: Cutout, compare: dict[str, str], values: dict[str, str]) -> bool:
    """expect.compare on one cutout: decode `what` from it and compare
    with `value`, a hex literal or a $ name, by `op`."""
    what, op = compare["what"], compare["op"]
    actual: int | None
    if what == "pom":
        actual = pom_value(c.ch2)
    elif what == "xpom0":
        four = xpom_value(c.ch2)
        actual = None if four is None else four[0]
    else:
        state = state_value(c)
        if state is None:
            actual = None
        else:
            actual = state[0] if what == "changeflags" else state[1]
    if actual is None:
        return False
    want = int(substitute(compare["value"], values).replace(" ", ""), 16)
    if op == "eq":
        return actual == want
    if op == "ne":
        return actual != want
    if op == "gt":
        return actual > want
    if op == "lt":
        return actual < want
    if op == "bits_set":
        return actual & want == want
    return actual & want == 0  # bits_clear


class Reporter:
    """Where a run's output goes. Every line goes to the log file when
    there is one; `detail` lines (steps, cutouts) reach the console
    only when `console` is set, so a quiet front end can print one
    line per scenario and keep the steps in the log. The log is
    flushed after every line, so a run that is cut short leaves a
    complete log. With a wire log set, every log line and the start of
    every step go into it too, so the station's lines can be read in
    the context of the steps."""

    wire: WireLog | None = None

    def __init__(self, console: bool = True, log: TextIO | None = None) -> None:
        self.console = console
        self.log = log

    def line(self, text: str = "") -> None:
        print(text)
        self._log(text)

    def detail(self, text: str = "") -> None:
        if self.console:
            print(text)
        self._log(text)

    def step(self, res: StepResult) -> None:
        for text in step_lines(res):
            self.detail(text)

    def scenario_start(self, sc: Scenario) -> None:
        """Called before each scenario; a quiet front end shows the
        name here so that a long scenario is not a silent console."""

    def progress(self, done: int, want: int) -> None:
        """Called as a step's cutout window fills: `done` of `want`
        cutouts collected so far."""

    def scenario_done(self, sc: Scenario, results: list[StepResult]) -> None:
        """Called after each scenario; a quiet front end prints its
        one line here."""

    def wire_note(self, text: str) -> None:
        """A note in the wire log only."""
        if self.wire is not None:
            self.wire.note(text)

    def _log(self, text: str) -> None:
        if self.log is not None:
            self.log.write(text + "\n")
            self.log.flush()
        self.wire_note(text)


class Interrupted(Exception):
    """Ctrl-C during a scenario: the steps run so far, the always steps
    (restores) included, are in `results`."""

    def __init__(self, results: list[StepResult]) -> None:
        super().__init__("interrupted by the user")
        self.results = results


def send_copies(ctl: Controller, packet: bytes, copies: int) -> None:
    """Send the copies of a step's packet. An idle packet goes between
    two copies, so that the copies are more than 5 ms apart: RCN-211 6
    obliges a decoder to take packets to its address only then, and
    RCN-214 2.4 lets the two copies of a CV write be apart as long as
    no other packet to the decoder comes between. DCC-A packets
    (address 254) go back to back, as RCN-218 1.2 allows."""
    if packet_kind(packet) == "dcca":
        ctl.send(packet, copies)
        return
    for n in range(copies):
        if n:
            ctl.send(IDLE_PACKET, 1)
        ctl.send(packet, 1)


class Feeder:
    """The speed packets that fill a step's window.

    A step is judged on the cutouts after packets to its address, and
    most steps send fewer copies than their window holds. The runner
    then sends speed packets to the address itself, each with an idle
    packet before it, so that two packets to the decoder never go out
    back to back (RCN-211 6 asks a decoder to take packets to its
    address that are at least 5 ms apart). The count is fixed by the
    step; only the reply-time rule adds to it.

    A speed packet is in flight from when it is sent until the stream
    has read its cutout: `in_flight` counts those whose cutouts have
    not come in from the station, `buffered` those that have come in
    and wait in the stream's buffer. No clock is read here: what is
    sent depends only on the cutouts read, so a replay of a wire log
    sends the same lines."""

    def __init__(self, ctl: Controller) -> None:
        self.ctl = ctl
        # The speed packet for the step, or None for an address that is
        # not a vehicle's, which is never fed.
        self.speed: bytes | None = None
        self.owed = 0  # speed packets the window still needs
        self.in_flight = 0  # sent; their cutouts not yet from the station
        self.buffered = 0  # speed packet cutouts in the stream's buffer
        # Copies of the step's own packet not yet come in, when that
        # packet is the speed packet itself: they come before the fed
        # ones and are not counted as fed. Any other own packet cannot
        # be taken for a fed one, and every step ends with no fed packet
        # in flight (Stream.settle), so none is left from the step before.
        self.own_left = 0

    def start(self, sent: bytes, copies: int, spd: bytes, window: int) -> None:
        """Feed a step that sent `copies` of `sent` with a window of
        `window` cutouts: the window less the copies, to the address of
        `sent`, unless that is not a vehicle address."""
        self.in_flight = 0
        if packet_kind(sent) == "vehicle":
            self.speed = address_bytes(sent) + spd
            self.owed = max(0, window - copies)
        else:
            self.speed = None
            self.owed = 0
        self.own_left = copies if sent == self.speed else 0
        self.top_up()

    def ahead(self) -> int:
        """Speed packets sent whose cutouts the stream has not read."""
        return self.in_flight + self.buffered

    def arrived(self, got: list[Cutout]) -> None:
        """Count the speed packets whose cutouts have come in."""
        for c in got:
            if c.packet != self.speed:
                continue
            self.buffered += 1
            if self.own_left:
                self.own_left -= 1  # the step's own speed packet
            else:
                self.in_flight = max(0, self.in_flight - 1)

    def top_up(self) -> None:
        """Send idle and speed pairs while the window is owed packets
        and fewer than FEED_AHEAD are in flight."""
        if self.speed is None:
            return
        while self.owed > 0 and self.ahead() < FEED_AHEAD:
            # A refused packet leaves the window to fill as it can. The
            # step is then judged on what came, and the scenario's
            # always steps still run, which an exception would prevent.
            try:
                self.ctl.send(IDLE_PACKET, 1)
                self.ctl.send(self.speed, 1)
            except LinkLost:
                raise
            except ControllerError:
                self.owed = 0
                return
            self.owed -= 1
            self.in_flight += 1


class Stream:
    """A cursor over the controller's cutouts with a read-ahead buffer,
    so that a cutout read while looking for the sent packet is not lost
    to the window that follows it. The stream's Feeder sends the speed
    packets that fill a window."""

    def __init__(
        self,
        ctl: Controller,
        cursor: Cursor,
        progress: Callable[[int, int], None] | None = None,
    ) -> None:
        self.ctl = ctl
        self.cursor = cursor
        self.buffer: list[Cutout] = []
        # Told (cutouts collected, cutouts wanted) as a window fills, so
        # a front end can show progress inside a long step.
        self.progress = progress
        self.clock = clock_of(ctl)
        self.feeder = Feeder(ctl)

    def next(self, deadline: float) -> Cutout | None:
        while not self.buffer:
            if self.clock.monotonic() >= deadline:
                return None
            got, self.cursor = self.ctl.cutouts(self.cursor)
            self.feeder.arrived(got)
            self.buffer.extend(got)
            if not got:
                self.clock.sleep(0.05)
        c = self.buffer.pop(0)
        if c.packet == self.feeder.speed:
            self.feeder.buffered -= 1
        return c

    def find_sent(self, packet: bytes) -> bool:
        """Read up to the sent packet's own cutout, which stays unread:
        a reply to LOGON_ENABLE or SELECT comes in that cutout."""
        deadline = self.clock.monotonic() + SEND_TIMEOUT_S
        while (c := self.next(deadline)) is not None:
            if c.packet == packet:
                self.rewind([c])
                return True
        return False

    def feed(self, sent: bytes, copies: int, spd: bytes, window: int) -> None:
        """Start feeding the window of a step that has just sent
        `copies` of `sent`; called before find_sent, so that the first
        pairs queue behind the step's own packet."""
        self.feeder.start(sent, copies, spd, window)

    def feed_rest(self, addr: int, want: int, vehicle: bool) -> None:
        """Feed the window of a step without a send: what the window
        lacks after the wanted cutouts already in the buffer and the
        speed packets whose cutouts have not yet come in. The speed
        packet stays the one to the address the scenario last sent to."""
        have = sum(1 for c in self.buffer if _wanted(c, addr, vehicle))
        self.feeder.owed = max(0, want - have - self.feeder.in_flight)
        self.feeder.top_up()

    def window(self, addr: int, want: int, vehicle: bool = False) -> list[Cutout]:
        """The next `want` cutouts after packets to addr, or, with
        `vehicle`, after packets to any vehicle address: channel 1
        alternates over every vehicle packet (RCN-217 5.2), not only
        those to the decoder's own address. The feeder tops up before
        each read; the time limit stays as a safeguard."""
        deadline = self.clock.monotonic() + CUTOUT_TIMEOUT_S + PER_CUTOUT_S * want
        out: list[Cutout] = []
        while len(out) < want:
            self.feeder.top_up()
            c = self.next(deadline)
            if c is None:
                break
            if _wanted(c, addr, vehicle):
                out.append(c)
                if self.progress is not None:
                    self.progress(len(out), want)
        return out

    def next_to(self, addr: int, end: float, batches: bool = False) -> Cutout | None:
        """The next cutout after a packet to addr that arrives before
        the time `end` (on the stream's clock), or None. With
        `batches`, REPLY_BATCH more speed packets are owed each time
        none is owed and none is in flight, so that the decoder stays
        addressed while a CV reply is awaited (RCN-217 5.1.1)."""
        while self.clock.monotonic() < end:
            fed = self.feeder
            if batches and fed.owed == 0 and fed.ahead() == 0:
                fed.owed = REPLY_BATCH
            fed.top_up()
            c = self.next(end)
            if c is None:
                return None
            if address_of(c.packet) == addr:
                return c
        return None

    def settle(self) -> None:
        """Take in the cutouts of the speed packets still in flight, so
        that a step ends with none of its packets outstanding. Without
        this, a packet left from the reply-time batches could be taken
        for the own packet of a next step that sends the speed packet
        itself. The cutouts stay in the buffer for a step that only
        watches. Nothing more is sent."""
        self.feeder.owed = 0
        deadline = self.clock.monotonic() + SEND_TIMEOUT_S
        while self.feeder.in_flight and self.clock.monotonic() < deadline:
            got, self.cursor = self.ctl.cutouts(self.cursor)
            self.feeder.arrived(got)
            self.buffer.extend(got)
            if not got:
                self.clock.sleep(0.05)

    def rewind(self, unread: list[Cutout]) -> None:
        """Hand back cutouts that were read and not used."""
        self.buffer[:0] = unread
        self.feeder.buffered += sum(1 for c in unread if c.packet == self.feeder.speed)


def _wanted(c: Cutout, addr: int, vehicle: bool) -> bool:
    """Whether a cutout counts in a window: after a packet to addr, or
    with `vehicle` after a packet to any vehicle address."""
    if vehicle:
        return packet_kind(c.packet) == "vehicle"
    return address_of(c.packet) == addr


def unmet(sc: Scenario, facts: dict[str, Any]) -> str:
    """Why the decoder profile does not meet the scenario's
    config, or "" if it does."""
    for key, want in sc.requires.items():
        if key not in facts:
            return f"needs {key} in the decoder profile"
        if facts[key] != want:
            return f"needs {key} = {str(want).lower()}, the profile has {facts[key]}"
    return ""


@dataclass(frozen=True)
class Sent:
    """What watch() must know about the packet a step sent, for the
    reply-time rule: the packet, and when its own cutout was seen (on
    the controller's clock)."""

    packet: bytes
    seen_at: float


def watch(
    stream: Stream,
    step: Step,
    values: dict[str, str],
    addr: int,
    decoder: str,
    sent: Sent | None = None,
) -> StepResult:
    """Read the step's window from the stream, judge it, check the
    invariants, and hand back the cutouts it did not use.

    A step without a send (`sent` None) is fed what its window lacks;
    a step with one was fed when it was sent (Stream.feed).

    The reply-time rule: when the step sent a CV read or write and any
    one matching cutout passes it (not `match: all`), the decoder has
    REPLY_TIME_S to answer. A step that expected bytes and has no match
    is then watched on until that time has passed, and fed speed
    packets in batches meanwhile. A step with an `uncertainty` is left
    alone: it records in which cutout a reply came, so its window is
    part of the question."""
    timed = (
        sent is not None
        and not step.expect.match_all
        and step.uncertainty is None
        and (is_cv_read(sent.packet) or is_cv_write(sent.packet))
    )
    vehicle = step.cutouts_after == "vehicle"
    if sent is None:
        stream.feed_rest(addr, step.cutout_window, vehicle)
    window = stream.window(addr, step.cutout_window, vehicle)
    res = judge(step, values, window, decoder)
    if timed and sent and res.expects_reply:
        end = sent.seen_at + REPLY_TIME_S
        # TODO - EFFICIENCY: each late cutout judges the whole window
        # again, so this loop is quadratic in the cutouts read. The
        # loop is bounded by REPLY_TIME_S, a few dozen cutouts.
        while res.verdict != PASS:
            late = stream.next_to(addr, end, batches=True)
            if late is None:
                break
            window.append(late)
            res = judge(step, values, window, decoder)
    stream.settle()
    res.findings = [
        (k, f) for k, c in enumerate(res.cutouts, start=1) for f in check(c)
    ]
    stream.rewind(window[len(res.cutouts) :])
    return res


def retry_send(
    ctl: Controller,
    res: StepResult,
    values: dict[str, str],
    addr: int,
    decoder: str,
    retry: config.Retry,
    progress: Callable[[int, int], None] | None = None,
) -> Stream | None:
    """Send a CV read, or a restore write, that drew no matching reply
    again, as copies (send_copies), until one passes or the retries run
    out. Each goes in
    res.retries; res.verdict is left alone. Returns the stream after the
    last retry, or None if none was sent."""
    stream = None
    sent = res.sent
    assert sent is not None
    for _ in range(1, retry.max_retries + 1):
        stream = Stream(ctl, ctl.mark(), progress)
        try:
            send_copies(ctl, sent, retry.repeat)
            spd = parse_hex(values["SPD"])
            stream.feed(sent, retry.repeat, spd, res.step.cutout_window)
        except LinkLost:
            raise
        except ControllerError as e:
            res.retries.append(StepResult(res.step, ERROR, sent, detail=str(e)))
            break
        if stream.find_sent(sent):
            seen = Sent(sent, clock_of(ctl).monotonic())
            again = watch(stream, res.step, values, addr, decoder, seen)
        else:
            why = f"the station reported no cutout for packet {hex_text(sent)}"
            again = StepResult(res.step, ERROR, detail=why)
        again.sent = sent
        res.retries.append(again)
        if again.verdict in (PASS, ERROR):
            break
    for n, r in enumerate(res.retries, start=1):
        r.retry, r.repeat = n, retry.repeat
    return stream


def run_scenario(
    ctl: Controller,
    sc: Scenario,
    params: RunParams,
    facts: dict[str, Any] | None = None,
    retry: config.Retry | None = None,
    report: Reporter | None = None,
    power_up_s: float = 0.0,
) -> list[StepResult]:
    """Run one scenario's steps. After a step's power cut the runner
    waits `power_up_s` before it sends, so that a decoder still
    starting up is not judged. With `retry`, a CV read, or a CV write
    in an always step (a restore), that drew no matching reply is sent
    again (config.Retry); without, never. A restore that is still not
    confirmed is warned about at once and listed in the summary. A
    Ctrl-C ends the step in hand, skips the rest, still runs the
    always steps, and then raises Interrupted with the results."""
    results: list[StepResult] = []
    stream: Stream | None = None
    addr = params.address
    unmet_reason = unmet(sc, facts or {})
    blocked = unmet_reason
    interrupted = False
    out = report if report is not None else Reporter()

    def add(res: StepResult) -> None:
        results.append(res)
        out.step(res)

    for step in sc.steps:
        out.wire_note(f"step {sc.name} {step.name}")
        lost_before = ctl.lost()
        try:
            # An always step runs after a block, to put things back; never
            # on a decoder the scenario was not meant for.
            if blocked and (unmet_reason or not step.always):
                add(StepResult(step, NOT_RUN, detail=blocked))
                continue
            if stream is None and step.send is None:
                add(StepResult(step, NOT_RUN, detail="nothing was sent to watch after"))
                continue
            if step.needs is not None:
                # A step that is only meaningful after another passed.
                needed = next(r for r in results if r.step.name == step.needs)
                if needed.verdict != PASS:
                    why = f"needs {step.needs!r}, which was {needed.verdict}"
                    add(StepResult(step, NOT_RUN, detail=why))
                    continue
            if step.unless is not None:
                # A step with nothing to do once another passed, such as
                # a restore write after a read that shows the original
                # value. The step's own verdict counts, not a pass on a
                # retry: a doubt ends in the step being run.
                check_res = next(r for r in results if r.step.name == step.unless)
                if check_res.verdict == PASS:
                    why = f"unless {step.unless!r}, which passed"
                    add(StepResult(step, NOT_RUN, detail=why))
                    continue
            values = params.values()
            sent = None
            seen: Sent | None = None
            if step.send is not None:
                needs = [n for n in NEEDS_DID if f"${n}" in step.send.packet]
                if needs and "UID" not in values:
                    blocked = (
                        blocked or "no decoder ID: give --did or capture one first"
                    )
                    add(StepResult(step, NOT_RUN, detail=blocked))
                    continue
                try:
                    sent = build_packet(step.send, values)
                    # Every $ name the expected reply uses must have a value
                    # too, or the step is not run rather than sent blind.
                    for pat in (step.expect.ch1, step.expect.ch2, step.expect.bundled):
                        if pat is not None:
                            substitute(pat, values)
                except ScenarioError as e:
                    blocked = blocked or str(e)
                    add(StepResult(step, NOT_RUN, detail=str(e)))
                    continue
                addr = address_of(sent)
                try:
                    if step.power_cut_ms:
                        ctl.power_cut(step.power_cut_ms / 1000)
                        out.wire_note(f"power back; waiting {power_up_s} s")
                        clock_of(ctl).sleep(power_up_s)
                    stream = Stream(ctl, ctl.mark(), out.progress)
                    send_copies(ctl, sent, step.send.repeat)
                    stream.feed(
                        sent,
                        step.send.repeat,
                        parse_hex(values["SPD"]),
                        step.cutout_window,
                    )
                except LinkLost:
                    raise
                except ControllerError as e:
                    blocked = blocked or str(e)
                    add(StepResult(step, ERROR, sent=sent, detail=str(e)))
                    continue
                if not stream.find_sent(sent):
                    why = f"the station reported no cutout for packet {hex_text(sent)}"
                    blocked = blocked or why
                    add(StepResult(step, ERROR, sent=sent, detail=why))
                    continue
                seen = Sent(sent, clock_of(ctl).monotonic())
            assert stream is not None  # load() makes step 1 send
            res = watch(stream, step, values, addr, sc.decoder, seen)
            res.sent = sent
            if (
                retry is not None
                and sent is not None
                and res.verdict != PASS
                and res.expects_reply
                and (is_cv_read(sent) or (step.always and is_cv_write(sent)))
            ):
                # A step after this one that only watches reads on from the
                # last retry, not from the first send.
                stream = (
                    retry_send(
                        ctl,
                        res,
                        values,
                        addr,
                        sc.decoder,
                        retry,
                        out.progress,
                    )
                    or stream
                )
            # A capture that draws nothing stops the scenario, so that
            # nothing is changed whose original is unknown; except on an
            # optional step, whose value the scenario may do without (a
            # later step that uses it is NOT_RUN by substitute()).
            lenient = step.level == "optional"
            if step.capture == "did":
                n = None if res.matched is None else bundle48(res.matched)
                if n is None or n >> 44 != 15:
                    why = "no ID15 reply to capture the decoder ID from"
                    if lenient:
                        res.detail = why
                    else:
                        blocked = blocked or why
                else:
                    maker_id, uid = (n >> 32) & 0xFFF, n & 0xFFFFFFFF
                    params = replace(params, maker=maker_id, uid=uid)
                    res.captured = {"DID": f"{maker_id:03X}:{uid:08X}"}
            name, kind = step.captures, step.capture_kind
            if name is not None and kind is not None:
                # A value read on a retry is the decoder's own value, so it
                # may be captured and later written back.
                got = res.answer()
                matched = None if got is None else got.matched
                taken = {} if matched is None else captured_values(kind, name, matched)
                on = "" if got is None or got is res else f" (retry {got.retry})"
                earlier = dict(params.captured).get(name)
                if not taken:
                    why = f"no {kind} value to capture as ${name}"
                    if lenient:
                        res.detail = why
                    else:
                        # Without the value nothing may be changed that could
                        # not be put back, so the scenario stops here.
                        blocked = blocked or why
                elif earlier is not None:
                    # A second capture under the same name confirms the
                    # first: a late reply to an earlier read can land in a
                    # read's window, and a restore must not write it.
                    if earlier != taken[name]:
                        why = (
                            f"two reads of ${name} differ: {earlier} then {taken[name]}"
                        )
                        blocked = blocked or why
                        res.detail = why
                    else:
                        res.detail = f"confirmed ${name} = {taken[name]}{on}"
                else:
                    params = replace(
                        params, captured=(*params.captured, *taken.items())
                    )
                    res.captured = dict(taken)
                    shown = ", ".join(f"${k} = {v}" for k, v in taken.items())
                    res.detail = f"captured {shown}{on}"
            lost = ctl.lost() - lost_before
            if lost:
                # A lost record may be the cutout that would have failed
                # the step, so no verdict can be given; what was captured
                # is kept, since it came from a record that did arrive.
                res.verdict = ERROR
                earlier = f" ({res.detail})" if res.detail else ""
                res.detail = (
                    f"the station lost {lost} cutout record(s) during the step;"
                    f" not judged{earlier}"
                )
            add(res)
        except KeyboardInterrupt:
            # The restores must still run, so the loop goes on with
            # every other step blocked; a second Ctrl-C stops it.
            interrupted = True
            blocked = blocked or "interrupted by the user"
            add(StepResult(step, NOT_RUN, detail="interrupted by the user"))
    checks = {s.unless for s in sc.steps if s.unless is not None}
    for res in results:
        if unconfirmed_restore(res, checks):
            out.line(
                f"  WARNING: restore not confirmed, the decoder may be left changed: {res.step.name}"
            )
    if interrupted:
        raise Interrupted(results)
    return results


def captured_values(kind: str, name: str, c: Cutout) -> dict[str, str]:
    """The $ names a capture of `kind` fills from the matched cutout, as
    hex text (scenario.CAPTURE_SUFFIXES), or {} if the reply holds no
    such value."""
    if kind == "cv":
        v = pom_value(c.ch2)
        return {} if v is None else {name: f"{v:02X}"}
    if kind == "xpom":
        four = xpom_value(c.ch2)
        if four is None:
            return {}
        out = {name: " ".join(f"{b:02X}" for b in four)}
        out |= {f"{name}{i}": f"{b:02X}" for i, b in enumerate(four)}
        return out
    state = state_value(c)
    if state is None:
        return {}
    return {f"{name}F": f"{state[0]:02X}", f"{name}C": f"{state[1]:03X}"}


def unconfirmed_restore(res: StepResult, checks: set[str] | None = None) -> bool:
    """An always step that ran and passed neither on its own send nor on
    a retry: what it was to put back may not be back. A step named in
    another step's `unless` (in `checks`) is a check, not a restore: when
    it does not pass, the step after it does the putting back and is
    judged on its own."""
    if checks and res.step.name in checks:
        return False
    return res.step.always and res.verdict != NOT_RUN and res.answer() is None


def not_run_reason(detail: str) -> str:
    """Why a step was not run, in five kinds, for the summary."""
    if "profile" in detail:
        return "profile"  # a value or fact the profile does not give
    if detail.startswith("needs "):
        return "needs"  # the step it builds on did not pass
    if detail.startswith("unless "):
        return "unless"  # a check passed, so the step had nothing to do
    if detail.startswith(("no ID15", "no cv value")):
        return "not offered"  # the scenario's opening reply never came
    return "earlier step"


# RCN-217 Table 13: the vehicle DYN variables by subindex, and the
# website's live-value column each one fills, if any.
DV_NAMES: dict[int, str] = {
    0: "real speed", 1: "real speed, part 2", 2: "load or normalised speed",
    3: "RailCom version", 4: "change flags", 5: "flag register",
    6: "input register", 7: "reception statistics",
    **{n: f"container {n - 7}" for n in range(8, 20)},
    20: "location", 21: "warnings and alarms", 22: "day distance",
    23: "service interval", 26: "temperature", 27: "direction state",
    34: "control deviation", 46: "track voltage", 47: "stopping distance",
}  # fmt: skip
DV_COLUMN: dict[int, str] = {
    0: "speed", 1: "speed", 2: "load", 26: "temp", 46: "volts", 7: "stats",
    27: "dir", **{n: "fuel" for n in range(8, 20)},
}  # fmt: skip


def dyn_subindices(ch2: bytes) -> list[int]:
    """The subindex of every DYN datagram in a vehicle channel 2,
    walking datagrams by length (RCN-217 Table 6)."""
    out = []
    i = 0
    while i < len(ch2):
        v = VALUE.get(ch2[i])
        if v is None:
            i += 1  # ACK or NACK
            continue
        n = VEHICLE_CH2_SYMBOLS.get(v >> 2)
        if n is None or i + n > len(ch2):
            break
        if v >> 2 == 7:
            sub = VALUE.get(ch2[i + 2])
            if sub is None:
                break
            out.append(sub)
        i += n
    return out


def dyn_seen(scenarios: list[dict[str, Any]], address: int) -> dict[int, int]:
    """How often each DYN subindex came in the cutouts after packets to
    `address`, over every step's window of the run. Windows do not
    overlap, so no cutout is counted twice."""
    seen: dict[int, int] = {}
    for sc in scenarios:
        for st in sc["steps"]:
            for c in st["cutouts"]:
                if address_of(bytes.fromhex(c["packet"])) != address:
                    continue
                for sub in dyn_subindices(bytes.fromhex(c["ch2"])):
                    seen[sub] = seen.get(sub, 0) + 1
    return dict(sorted(seen.items()))


def scenario_files(paths: list[Path]) -> list[Path]:
    """The files named, with a folder standing for every .json under it."""
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            files.extend(sorted(path.rglob("*.json")))
        else:
            files.append(path)
    return files


def below_full(layer: str) -> bool:
    """Whether the DYN windows of a run at `layer` were the short ones."""
    return LAYERS.index(layer) < LAYERS.index("full")


def summarise(
    scenarios: list[dict[str, Any]],
    address: int | None = None,
    layer: str = DEFAULT_LAYER,
) -> dict[str, Any]:
    """Verdicts by feature, NOT_RUN by reason, and a suggested value
    for each column of the website's decoder table: yes when any step
    of the feature passed; no when its steps ran and drew only no reply
    a deviation or ABSENT, as from a decoder that lacks it; tbd when none ran,
    or when the only answers failed, since a wrong answer still shows
    the feature is there. The suggestion is for a person to check.

    A reply that passed only on a retry counts towards yes too, since
    the decoder did answer; every step that was retried is listed under
    "retried" so that the person checking sees which."""
    by_feature: dict[str, dict[str, int]] = {}
    not_run: dict[str, int] = {}
    retried: list[dict[str, Any]] = []
    unrestored: list[dict[str, str]] = []
    readings: dict[str, list[dict[str, Any]]] = {}
    for sc in scenarios:
        # The always steps that only decide whether a restore is needed
        # (named in another step's unless) are not restores themselves.
        checks = {st["unless"] for st in sc["steps"] if st.get("unless")}
        for st in sc["steps"]:
            u = st.get("uncertainty")
            if u is not None and st["verdict"] not in (NOT_RUN, ERROR):
                # Which reading of an unclear clause the decoder is
                # consistent with: no verdict here is a fault.
                reading = u["passes"] if st["verdict"] == PASS else u["misses"]
                readings.setdefault(u["id"], []).append(
                    {
                        "scenario": sc.get("name", "?"),
                        "step": st["name"],
                        "verdict": st["verdict"],
                        "consistent_with": reading,
                    }
                )
            row = by_feature.setdefault(st["feature"], {})
            row[st["verdict"]] = row.get(st["verdict"], 0) + 1
            retries = st.get("retries", [])
            passed = [r["retry"] for r in retries if r["verdict"] == PASS]
            if st.get("expects_reply", True) and (st["verdict"] == PASS or passed):
                row["PASS with reply"] = row.get("PASS with reply", 0) + 1
            # Advisory findings rest on one reading of an open clause
            # and are listed, not counted (scenario-format.md,
            # "Invariants").
            invariants = _mandatory(st.get("invariants", []))
            invariants += sum(_mandatory(r["invariants"]) for r in retries)
            row["invariants"] = row.get("invariants", 0) + invariants
            if (
                st.get("always")
                and st["name"] not in checks
                and st["verdict"] != NOT_RUN
                and not (st["verdict"] == PASS or passed)
            ):
                unrestored.append({"scenario": sc.get("name", "?"), "step": st["name"]})
            if retries:
                retried.append(
                    {
                        "scenario": sc.get("name", "?"),
                        "step": st["name"],
                        "request": st["sent"],
                        "verdict": st["verdict"],
                        "retries": len(retries),
                        "repeat": retries[0]["repeat"],
                        "answered_on_retry": passed[0] if passed else None,
                    }
                )
            if st["verdict"] == NOT_RUN:
                why = not_run_reason(st["detail"])
                not_run[why] = not_run.get(why, 0) + 1
    web: dict[str, str] = {}
    for key in WEB_FEATURES:
        row = by_feature.get(key, {})
        if row.get("PASS with reply"):
            web[key] = "yes"
        elif row.get(FAIL) or not (
            row.get(NO_REPLY) or row.get(DEVIATION) or row.get(ABSENT)
        ):
            web[key] = "tbd"
        else:
            web[key] = "no"
    # A DYN variable seen anywhere in the run shows its live value.
    dyn: dict[int, int] = {} if address is None else dyn_seen(scenarios, address)
    for sub in dyn:
        col = DV_COLUMN.get(sub)
        if col is not None:
            web[col] = "yes"
    dyn_named = {f"{sub} {DV_NAMES.get(sub, 'reserved')}": n for sub, n in dyn.items()}
    if below_full(layer):
        # Below the full layer the DYN windows are short, and a variable
        # not seen in a short window is no evidence that the decoder
        # never sends it (one sent track voltage once in 580 cutouts).
        for col in set(DV_COLUMN.values()):
            if web.get(col) == "no":
                web[col] = "tbd"
    return {
        "layer": layer,
        "by_feature": by_feature,
        "not_run": not_run,
        "dyn_seen": dyn_named,
        "retried": retried,
        "restore_unconfirmed": unrestored,
        "readings": readings,
        "website_row": web,
    }


def print_summary(summary: dict[str, Any], out: Callable[[str], None] = print) -> None:
    cols = (PASS, FAIL, DEVIATION, ABSENT, NO_REPLY, NOT_RUN, ERROR, "invariants")
    out("\nfeature    " + " ".join(f"{c[:9]:>9}" for c in cols))
    for feature in FEATURES:
        row = summary["by_feature"].get(feature)
        if row:
            out(f"{feature:10} " + " ".join(f"{row.get(c, 0):9}" for c in cols))
    if summary["not_run"]:
        reasons = ", ".join(f"{k} {v}" for k, v in sorted(summary["not_run"].items()))
        out(f"NOT_RUN by reason: {reasons}")
    if summary.get("dyn_seen"):
        dyn = ", ".join(f"{k} ({v})" for k, v in summary["dyn_seen"].items())
        out(f"DYN seen: {dyn}")
    retried = summary.get("retried", [])
    if retried:
        out(f"retried CV reads and restores ({len(retried)}):")
        for r in retried:
            n = r["answered_on_retry"]
            got = "no retry passed" if n is None else f"passed on retry {n}"
            out(
                f"  {r['scenario']}: {r['step']}  {r['request']}"
                f"  {r['verdict']} once, {got} ({r['repeat']} copies)"
            )
    for r in summary.get("restore_unconfirmed", []):
        out(
            f"WARNING: restore not confirmed, the decoder may be left changed:"
            f" {r['scenario']}: {r['step']}"
        )
    readings = summary.get("readings", {})
    if readings:
        out("readings observed (tentative scenarios; practice, not a ruling):")
        for uid in sorted(readings):
            for r in readings[uid]:
                what = r["consistent_with"]
                seen = "no reading" if what is None else f"consistent with {what}"
                out(f"  {uid}: {seen}  ({r['scenario']}: {r['step']}, {r['verdict']})")
    # The suggested website row is for the author's own decoder table and
    # is shown only on request (--summary ... --website-row), so a run's
    # console, log and results never carry what could read as a rating.
    if "website_row" in summary:
        row = " ".join(f"{k}={v}" for k, v in summary["website_row"].items())
        out(f"website row (suggested): {row}")
        layer = summary.get("layer", DEFAULT_LAYER)
        if below_full(layer):
            out(
                f"a {layer} run: the live-value columns say tbd rather than no,"
                " since their windows are short; run the full layer to settle them"
            )


def _mandatory(findings: list[dict[str, Any]]) -> int:
    return sum(1 for f in findings if not f.get("advisory"))


def step_lines(res: StepResult) -> list[str]:
    """The lines a step's result is reported as: verdict and name, the
    matched cutout or the detail, the invariant findings, the retries."""
    sent = f"  sent {hex_text(res.sent)}" if res.sent else ""
    lines = []
    if res.retry:
        lines.append(f"    retry {res.retry}, {res.repeat} copies: {res.verdict}")
    else:
        lines.append(f"  {res.verdict:9} {res.step.name}{sent}")
    m = res.matched
    if m is not None:
        lines.append(
            f"            pkt {hex_text(m.packet)} ch1 {hex_text(m.ch1) or '-'}"
            f" ch2 {hex_text(m.ch2) or '-'}"
        )
    elif res.detail:
        lines.append(f"            {res.detail}")
    for k, f in res.findings:
        kind = "advisory invariant" if f.advisory else "invariant"
        lines.append(f"            {kind} {f.rule} in cutout {k}: {f.detail}")
    for r in res.retries:
        lines.extend(step_lines(r))
    return lines


def print_step(res: StepResult) -> None:
    for text in step_lines(res):
        print(text)


def _cutout(c: Cutout) -> dict[str, Any]:
    return {
        "packet": hex_text(c.packet),
        "ch1": hex_text(c.ch1),
        "ch2": hex_text(c.ch2),
        "framing_error": c.framing_error,
    }


def _attempt_json(res: StepResult) -> dict[str, Any]:
    """The parts of a result that differ between a send and its retry."""
    return {
        "sent": None if res.sent is None else hex_text(res.sent),
        "verdict": res.verdict,
        "detail": res.detail,
        "matched_cutout": None if res.matched is None else len(res.cutouts),
        "captured": res.captured,
        "cutouts": [_cutout(c) for c in res.cutouts],
        "invariants": [
            {"cutout": k, "rule": f.rule, "detail": f.detail, "advisory": f.advisory}
            for k, f in res.findings
        ],
    }


def step_json(res: StepResult) -> dict[str, Any]:
    s = res.step
    return {
        "name": s.name,
        "id": s.id,
        "feature": s.feature,
        "expects_reply": res.expects_reply,
        "level": s.level,
        "always": s.always,
        "unless": s.unless,
        "power_cut_ms": s.power_cut_ms,
        "uncertainty": None if s.uncertainty is None else vars(s.uncertainty),
        "cites": [vars(c) for c in s.cites],
        "send": None if s.send is None else vars(s.send),
        "expect": {
            "ch1": s.expect.ch1,
            "ch2": s.expect.ch2,
            "bundled": s.expect.bundled,
            "match": "all" if s.expect.match_all else "any",
            "compare": s.expect.compare,
        },
        **_attempt_json(res),
        "retries": [
            {"retry": r.retry, "repeat": r.repeat, **_attempt_json(r)}
            for r in res.retries
        ],
    }


def vector_lines(
    run: dict[str, Any], scenario: str, results: list[StepResult]
) -> list[str]:
    """One line per cutout seen, controller-free (docs/reference/output-formats.md)."""
    out = []
    request: bytes | None = None  # a watching step answers the last send
    repeat = 0
    for res in results:
        if res.sent is not None and res.step.send is not None:
            request, repeat = res.sent, res.step.send.repeat
        # A step's own send, then each retry of it with its copies.
        attempts = [(res, repeat)] + [(r, r.repeat) for r in res.retries]
        for att, copies in attempts:
            for k, c in enumerate(att.cutouts, start=1):
                line = {
                    "date": run["date"],
                    "decoder": run["decoder"],
                    "scenario": scenario,
                    "step": res.step.name,
                    "id": res.step.id,
                    "feature": res.step.feature,
                    "request": None if request is None else hex_text(request),
                    "repeat": copies,
                    "retry": att.retry,
                    "cutout": k,
                    **_cutout(c),
                    "matched": c is att.matched,
                    "verdict": att.verdict,
                }
                if res.step.uncertainty is not None:
                    line["uncertainty"] = res.step.uncertainty.id
                out.append(json.dumps(line))
    return out


def _parse_did(text: str) -> tuple[int, int]:
    maker, _, uid = text.partition(":")
    return int(maker, 16), int(uid, 16)


def resummarise(paths: list[Path], website_row: bool = False) -> int:
    """Summarise recorded results files together, for one decoder.
    Steps recorded before results format 4 get their feature and
    whether they expected a reply from the scenario files as they are
    now, matched by scenario and step name; a step no longer found is
    counted under "?"."""
    tags: dict[tuple[str, str], tuple[str, bool]] = {}
    for f in sorted(Path("scenarios").rglob("*.json")):
        sc = load(f)
        for st in sc.steps:
            pats = [p for p in (st.expect.ch1, st.expect.ch2, st.expect.bundled) if p]
            tags[(sc.name, st.name)] = (st.feature, bool(pats))
    scenarios: list[dict[str, Any]] = []
    addresses = set()
    layer = DEFAULT_LAYER
    for path in paths:
        run = json.loads(path.read_text())
        addresses.add(run["parameters"]["address"])
        # The lowest layer among the runs decides what the row may say.
        if LAYERS.index(run.get("layer", DEFAULT_LAYER)) < LAYERS.index(layer):
            layer = run["layer"]
        for sc in run["scenarios"]:
            for st in sc["steps"]:
                feature, reply = tags.get((sc["name"], st["name"]), ("?", True))
                st.setdefault("feature", feature)
                st.setdefault("expects_reply", reply)
            scenarios.append(sc)
    if len(addresses) != 1:
        print(
            f"results are for several addresses: {sorted(addresses)}", file=sys.stderr
        )
        return 2
    summary = summarise(scenarios, addresses.pop(), layer)
    if not website_row:
        del summary["website_row"]
    print_summary(summary)
    return 0


def new_run_dir(out: Path, dec: config.Decoder) -> Path:
    """runs/<date-time>-<maker>-<model>/, created, and runs/latest.txt
    pointing at it."""
    stamp = datetime.datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
    name = f"{stamp}-{dec.maker}-{dec.model}".replace(" ", "_")
    run_dir = out / name
    n = 1
    while run_dir.exists():  # two runs in one second, as a quick replay
        n += 1
        run_dir = out / f"{name}-{n}"
    run_dir.mkdir(parents=True)
    (out / "latest.txt").write_text(f"{run_dir}\n")
    return run_dir


SCENARIOS = Path(__file__).resolve().parents[2] / "scenarios"
# The wire log note that records what a run was given, so that a
# replay of the log runs the same scenarios with the same settings.
SETTINGS_NOTE = "settings "


def settings_note(
    dec: config.Decoder, retry: config.Retry, seed: int, names: list[str]
) -> str:
    """The settings note: the decoder profile, the retry settings, the
    seed and the scenarios in the order they run, as one JSON line."""
    data = {
        "seed": f"{seed:08X}",
        "decoder": asdict(dec),
        "retry": asdict(retry),
        "scenarios": names,
    }
    return SETTINGS_NOTE + json.dumps(data, sort_keys=True)


@dataclass(frozen=True)
class Recorded:
    dec: config.Decoder
    retry: config.Retry
    seed: int
    names: list[str]


def recorded_settings(host: str) -> Recorded | None:
    """For a `replay:<wire.log>` host, the settings the recorded run
    was given; None for any other host, and for a log written before
    the note was added, whose replay must be given the settings."""
    if not host.startswith("replay:"):
        return None
    path = Path(host.removeprefix("replay:"))
    for _, direction, data in read_log(path.read_text()):
        text = data.decode()
        if direction == "#" and text.startswith(SETTINGS_NOTE):
            got = json.loads(text.removeprefix(SETTINGS_NOTE))
            return Recorded(
                config.Decoder(**got["decoder"]),
                config.Retry(**got["retry"]),
                int(got["seed"], 16),
                list(got["scenarios"]),
            )
    print(
        f"replay: {path} has no settings note; using the settings given",
        file=sys.stderr,
    )
    return None


def in_order(scenarios: list[Scenario], names: list[str]) -> list[Scenario]:
    """The scenarios named, in the order named."""
    by_name = {sc.name: sc for sc in scenarios}
    missing = [n for n in names if n not in by_name]
    if missing:
        raise ValueError(f"the recording ran scenarios not here: {missing}")
    return [by_name[n] for n in names]


def run_suite(
    scenarios: list[Scenario],
    ctl: Controller,
    dec: config.Decoder,
    retry: config.Retry,
    layer: str,
    run_dir: Path,
    seed: int | None,
    report: Reporter,
) -> int:
    """Run the scenarios on an open controller and write results.json
    and vectors.jsonl under run_dir after every scenario, so a run cut
    short leaves complete files. Returns the exit status: 0 when no
    step failed, 1 on a FAIL, an ERROR or a mandatory invariant
    finding, 130 after a Ctrl-C. The controller is closed whatever
    happens, which on a KLUG switches the track off."""
    now = datetime.datetime.now().astimezone()
    # A station ID the decoder has not seen, or a session ID changed by
    # more than 1, forces a fresh logon (RCN-218 7.1). Every scenario
    # gets new station IDs and a new session, drawn from a seeded
    # generator so that a run can be repeated exactly; on the bench a
    # new station ID alone did not always do it (2026-10-29).
    if seed is None:
        seed = random.randrange(1, 1 << 32)
    ids = random.Random(seed)
    report.line(f"seed {seed:08X}")
    maker, uid = _parse_did(dec.did) if dec.did else (None, None)
    run: dict[str, Any] = {
        "format": "decoder-railcom-scenarios/14",
        "layer": layer,
        "date": now.isoformat(timespec="seconds"),
        "harness": version(),
        "decoder": {"maker": dec.maker, "model": dec.model, "firmware": dec.firmware},
        "controller": ctl.describe(),
        "parameters": {
            "profile": dec.name,
            "address": dec.address,
            "empty_address": dec.empty_address,
            "long_address": dec.long_address,
            "benign_cv": dec.benign_cv,
            "missing_cv": dec.missing_cv,
            "speed": dec.speed,
            "power_up_s": dec.power_up_s,
            "facts": dec.facts,
            "seed": f"{seed:08X}",
            "retry": vars(retry),
        },
        "scenarios": [],
    }
    vectors: list[str] = []

    def write() -> None:
        (run_dir / "results.json").write_text(json.dumps(run, indent=2) + "\n")
        (run_dir / "vectors.jsonl").write_text("".join(v + "\n" for v in vectors))

    interrupted = False
    stopped: str | None = None
    try:
        for sc in scenarios:
            zid, zid2 = ids.sample(range(1, 0xFFFF), 2)
            session = ids.randrange(0, 0xF8)  # room for $S1 .. $S7
            params = RunParams(
                dec.address,
                zid,
                zid2,
                session,
                maker,
                uid,
                dec.empty_address,
                dec.long_address,
                dec.benign_cv,
                dec.missing_cv,
                dec.speed,
            )
            dcca = f"  (zid {zid:04X} {zid2:04X}, session {session:02X})"
            report.detail(f"\n{sc.name}" + (dcca if sc.uses_dcca else ""))
            report.scenario_start(sc)
            try:
                results = run_scenario(
                    ctl, sc, params, dec.facts, retry, report, dec.power_up_s
                )
            except Interrupted as e:
                results = e.results
                interrupted = True
                run["interrupted"] = sc.name
            except LinkLost as e:
                # The steps of this scenario so far are not kept: its
                # restores could not run, and the run ends here.
                stopped = f"{sc.name}: {e}"
                run["stopped"] = stopped
                report.line(f"\nrun stopped in {stopped}")
                break
            run["scenarios"].append(
                {
                    "name": sc.name,
                    "file": sc.path.name,
                    "standard": sc.standard,
                    "area": sc.area,
                    "depth": sc.depth,
                    "status": sc.status,
                    "decoder": sc.decoder,
                    "config": sc.config,
                    "notes": sc.notes,
                    "zid": f"{zid:04X}",
                    "zid2": f"{zid2:04X}",
                    "session": f"{session:02X}",
                    "steps": [step_json(r) for r in results],
                }
            )
            vectors += vector_lines(run, sc.name, results)
            write()
            report.scenario_done(sc, results)
            if interrupted:
                report.line(f"interrupted during {sc.name}; its restores were run")
                break
    finally:
        ctl.close()
        write()
    run["summary"] = summarise(run["scenarios"], dec.address, layer)
    run["summary"]["lost_records"] = ctl.lost()
    del run["summary"]["website_row"]  # on request only, see print_summary
    write()
    print_summary(run["summary"], report.detail)
    counts: dict[str, int] = {}
    findings = 0
    advisory = 0
    for sc_json in run["scenarios"]:
        for st in sc_json["steps"]:
            counts[st["verdict"]] = counts.get(st["verdict"], 0) + 1
            attempts = [st, *st["retries"]]
            total = sum(len(a["invariants"]) for a in attempts)
            findings += sum(_mandatory(a["invariants"]) for a in attempts)
            advisory += total - sum(_mandatory(a["invariants"]) for a in attempts)
    summary = ", ".join(f"{k} {v}" for k, v in sorted(counts.items()))
    report.line(
        f"\n{run_dir}: {summary}; invariant findings {findings}"
        f" (advisory invariant findings {advisory}, not counted)"
    )
    if ctl.lost():
        report.line(
            f"the station lost {ctl.lost()} cutout record(s); the steps they"
            " fell in are ERROR"
        )
    if stopped is not None:
        report.line(f"run stopped early: {stopped}")
        return 2
    if interrupted:
        return 130
    return 1 if counts.get(FAIL) or counts.get(ERROR) or findings else 0


def version() -> str:
    """The harness version from the VERSION file, with the git
    describe text when the checkout has git, for every results file
    and log."""
    root = Path(__file__).resolve().parents[2]
    text = (root / "VERSION").read_text().strip()
    try:
        git = subprocess.run(
            ["git", "-C", str(root), "describe", "--always", "--dirty"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return text
    if git.returncode == 0 and git.stdout.strip():
        return f"{text} ({git.stdout.strip()})"
    return text


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="decoder-railcom", description=__doc__.split("\n")[0]
    )
    p.add_argument("scenarios", nargs="*", type=Path)
    p.add_argument(
        "--summary",
        type=Path,
        nargs="+",
        default=None,
        metavar="RESULTS",
        help="summarise results.json files already recorded, then stop",
    )
    p.add_argument("--check", action="store_true", help="validate the files only")
    p.add_argument(
        "--website-row",
        action="store_true",
        help="with --summary: also print the suggested row for the author's "
        "decoder table",
    )
    p.add_argument(
        "--layer",
        choices=LAYERS,
        default=DEFAULT_LAYER,
        help="run the scenarios of this layer and the layers below it "
        f"(default {DEFAULT_LAYER}; tentative adds the scenarios for the unclear clauses)",
    )
    p.add_argument(
        "--config",
        type=Path,
        default=None,
        help="configuration file (default: ./decoder-railcom.toml if it exists)",
    )
    p.add_argument("--decoder", default=None, help="decoder profile in the file")
    p.add_argument("--controller", choices=DRIVERS, default=None)
    p.add_argument("--host", default=None)
    p.add_argument("--port", type=int, default=None)
    p.add_argument("--address", type=int, default=None, help="vehicle decoder address")
    p.add_argument("--maker", default=None, help="decoder maker, for the results")
    p.add_argument("--model", default=None)
    p.add_argument("--firmware", default=None)
    p.add_argument(
        "--seed",
        type=lambda x: int(x, 16),
        default=None,
        help="hex seed for the station IDs (default: random; printed)",
    )
    p.add_argument("--did", default=None, help="maker:uid in hex, e.g. 0AB:12345678")
    p.add_argument("--out", type=Path, default=Path("runs"))
    a = p.parse_args(argv)

    if a.summary:
        return resummarise(a.summary, a.website_row)
    if not a.scenarios and Path("scenarios").is_dir():
        a.scenarios = [Path("scenarios")]
    if not a.scenarios:
        p.error("give scenario files or folders, or --summary with results files")
    try:
        scenarios = [load(path) for path in scenario_files(a.scenarios)]
    except ScenarioError as e:
        print(f"invalid: {e}", file=sys.stderr)
        return 2
    if a.check:
        # A check covers every file given, whatever the layer.
        for sc in scenarios:
            print(f"ok  {sc.path}  ({len(sc.steps)} steps)")
        return 0
    left_out = [sc for sc in scenarios if not sc.in_layer(a.layer)]
    scenarios = [sc for sc in scenarios if sc.in_layer(a.layer)]
    if left_out:
        print(f"layer {a.layer}: {len(left_out)} scenarios of a higher layer left out")
    try:
        cfg = config.load(config.default_path(a.config), a.decoder)
    except config.ConfigError as e:
        print(f"configuration: {e}", file=sys.stderr)
        return 2

    # An option given on the command line wins over the file.
    dec, ctl_cfg = cfg.decoder, cfg.controller
    driver = a.controller or ctl_cfg.driver
    host = a.host or ctl_cfg.host
    port = a.port or ctl_cfg.port
    address = a.address or dec.address
    maker_name = a.maker or dec.maker
    model = a.model or dec.model
    firmware = a.firmware or dec.firmware
    did = a.did or dec.did
    if driver not in DRIVERS:
        print(f"configuration: unknown driver {driver!r}", file=sys.stderr)
        return 2
    if host is None:
        print(
            "configuration: no host; set [controller] host or --host", file=sys.stderr
        )
        return 2

    dec = replace(
        dec, address=address, maker=maker_name, model=model, firmware=firmware, did=did
    )
    retry = cfg.retry
    seed = a.seed if a.seed is not None else random.randrange(1, 1 << 32)
    try:
        recorded = recorded_settings(host)
        if recorded is not None:
            # A replay runs what the recording ran, as it was given.
            dec, retry, seed = recorded.dec, recorded.retry, recorded.seed
            scenarios = in_order(
                [load(path) for path in scenario_files([SCENARIOS])],
                recorded.names,
            )
    except (OSError, ValueError, ScenarioError) as e:
        print(f"replay: {e}", file=sys.stderr)
        return 2
    run_dir = new_run_dir(a.out, dec)
    # Every line to and from the station, for diagnosing a run on a
    # station that is not here (drivers/wire.py).
    with (
        open(run_dir / "log.txt", "w") as log,
        open(run_dir / "wire.log", "w") as wire_file,
    ):
        wire = WireLog(wire_file)
        wire.note(f"harness {version()}")
        wire.note(f"controller {driver} {host} {port}")
        wire.note(settings_note(dec, retry, seed, [sc.name for sc in scenarios]))
        try:
            ctl = open_controller(driver, host, port, wire)
        except ControllerError as e:
            print(f"controller: {e}", file=sys.stderr)
            return 2
        report = Reporter(console=True, log=log)
        report.wire = wire
        return run_suite(scenarios, ctl, dec, retry, a.layer, run_dir, seed, report)


if __name__ == "__main__":
    sys.exit(main())
