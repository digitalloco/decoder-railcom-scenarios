"""Scenario files: loading, checking, and the $ parameters.

A scenario is validated against schema/scenario.schema.json, then
every pattern is expanded and compiled and every $ name checked, so a
bad file fails at load time, not half-way through a bench run.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from decoder_railcom.code import crc8
from decoder_railcom.config import FACT_TYPES
from decoder_railcom.dcc import parse_hex
from decoder_railcom.macros import compile_pattern
from decoder_railcom.schema import load_validator

_PARAM = re.compile(r"\$([A-Z][A-Z0-9]*)")

# Every $ name a scenario may use; values come from RunParams.values().
PARAM_NAMES = (
    "A", "ADR1", "ADR2", "AT", "AT00", "AT01", "E", "ZID", "ZID2",
    "S", "S1", "S2", "S3", "S4", "S5", "S6", "S7",
    "MH", "ML", "UID", "CRC", "CRCX",
    "L", "LADR1", "LADR2", "LAT", "LAT00", "LAT01", "BRD", "BWR", "BBIT",
    "XRD", "UIDX", "WISH", "SPD", "AL", "BX",
)  # fmt: skip
CHECK_BYTES = ("CRC", "CRCX")  # computed last, from the bytes before
NEEDS_DID = ("MH", "ML", "UID")
# $ names whose value comes from the decoder profile, with its key.
FROM_PROFILE = {
    "E": "empty_address",
    "L": "long_address",
    "LADR1": "long_address",
    "LADR2": "long_address",
    "LAT": "long_address",
    "BRD": "benign_cv",
    "BWR": "benign_cv",
    "BBIT": "benign_cv",
    "LAT00": "long_address",
    "LAT01": "long_address",
    "XRD": "missing_cv",
    "BX": "benign_cv",
}
_CAPTURE = re.compile(r"did|(cv|xpom|state):([A-Z][A-Z0-9]*)")
# The $ names a capture of each kind fills, as suffixes of its name:
# cv: the byte; xpom: the four bytes, then each one; state: the ID13
# changeflags (F) and changecount (C).
CAPTURE_SUFFIXES = {
    "cv": ("",),
    "xpom": ("", "0", "1", "2", "3"),
    "state": ("F", "C"),
}

# expect.compare: what is compared, the operators, and the value's width
# in hex digits.
COMPARE_WHAT = {"pom": 2, "xpom0": 2, "changeflags": 2, "changecount": 3}
COMPARE_OPS = ("eq", "ne", "gt", "lt", "bits_set", "bits_clear")


# The feature a step tests. The first thirteen are the features that
# the feature row of a summary reports (--summary --website-row), in
# that order; the rest are counted but have no place in the row. The
# schema's enum must match this list (a test checks).
WEB_FEATURES = (
    "ch1", "pom", "xpom", "dcca", "search",
    "speed", "load", "temp", "volts", "fuel", "stats", "dir", "hicur",
)  # fmt: skip
OTHER_FEATURES = ("ch2", "silence", "dyn", "block", "location", "cvauto", "accessory")
FEATURES = WEB_FEATURES + OTHER_FEATURES
# The layers a run can stop at, lowest first; a run at a layer
# includes the layers below it (docs/reference/scenario-format.md, "Depth and
# status"). A scenario's `depth` is the lowest of the first three it
# belongs to. The last layer, tentative, holds the scenarios with
# `status` tentative, which record readings of the unclear clauses and
# judge nothing; the default run stops at full.
LAYERS = ("triage", "light", "full", "tentative")
DEPTHS = LAYERS[:3]
STATUSES = ("firm", "tentative")
DEFAULT_LAYER = "full"
# The folders under scenarios/: one per standard, and under it one per
# functional area. A scenario is under the standard whose requirement
# it tests (docs/reference/scenario-format.md, "Folders").
AREAS = {
    "rcn-217": (
        "silence",
        "channel-1",
        "channel-2",
        "pom",
        "xpom",
        "dyn",
        "cv-auto",
        "location",
        "accessory",
    ),
    "rcn-218": ("logon", "assign", "select", "state", "session"),
    "rcn-225": ("cv-page", "identity"),
}


class ScenarioError(ValueError):
    pass


@dataclass(frozen=True)
class Send:
    packet: str  # hex bytes with $ names, no XOR, $CRC last if wanted
    repeat: int


@dataclass(frozen=True)
class Expect:
    ch1: str | None
    ch2: str | None
    match_all: bool
    # Over the bytes of both channels as one string, ch1 first: for a
    # DCC-A reply, which spans the two (RCN-218 4).
    bundled: str | None = None
    # A check on a decoded value of the matched cutout: keys what, op,
    # value (COMPARE_WHAT, COMPARE_OPS; the value hex or a $ name).
    compare: dict[str, str] | None = None


@dataclass(frozen=True)
class Cite:
    document: str
    clause: str
    item: str


@dataclass(frozen=True)
class Uncertainty:
    """A step that tells two readings of an unclear clause apart
    (docs/reference/coverage.md, the U list): a PASS is consistent with the
    `passes` reading, a mismatch with the `misses` one, if given."""

    id: str  # U-nn
    passes: str
    misses: str | None = None


@dataclass(frozen=True)
class Step:
    name: str
    send: Send | None
    capture: str | None
    expect: Expect
    cutout_window: int
    cites: tuple[Cite, ...]
    level: str
    note: str | None
    # Run even after an earlier step stopped the scenario: for putting
    # back what the scenario changed.
    always: bool = False
    cutouts_after: str = "address"  # or "vehicle": after any vehicle packet
    feature: str = ""  # the step's own, or the scenario's
    power_cut_ms: int = 0  # track power off this long before the send
    uncertainty: Uncertainty | None = None  # a tentative step
    # The name of an earlier step that must have passed for this one
    # to mean anything; otherwise NOT_RUN rather than a trivial PASS.
    needs: str | None = None
    # The name of an earlier step whose pass makes this one needless:
    # NOT_RUN when that step passed. For a restore write after a read
    # that shows the original value is still there.
    unless: str | None = None
    # Stable key: the scenario name and a number never reused
    # ("pom-read-03"). Last, with a default, because tests build
    # steps positionally.
    id: str = ""

    @property
    def captures(self) -> str | None:
        """The $ name a cv, xpom or state capture fills, if any."""
        m = _CAPTURE.fullmatch(self.capture or "")
        return m.group(2) if m else None

    @property
    def capture_kind(self) -> str | None:
        """cv, xpom or state, or None (including for did)."""
        m = _CAPTURE.fullmatch(self.capture or "")
        return m.group(1) if m else None


@dataclass(frozen=True)
class Scenario:
    name: str
    description: str
    decoder: str  # vehicle or accessory: which datagram table applies
    config: dict[str, Any]  # facts the decoder profile must state
    notes: str  # what the scenario assumes, writes and restores
    steps: tuple[Step, ...]
    path: Path
    standard: str = "rcn-217"  # the folder: the standard it tests
    area: str = "pom"  # the sub-folder: the functional area
    depth: str = DEFAULT_LAYER  # triage, light or full (DEPTHS)
    status: str = "firm"  # firm gives verdicts, tentative readings
    slow: bool = False  # takes more than about a minute on its own

    @property
    def layer(self) -> str:
        """The lowest run the scenario is in: its depth, or tentative."""
        return "tentative" if self.status == "tentative" else self.depth

    def in_layer(self, layer: str) -> bool:
        """Whether a run at `layer` includes this scenario."""
        return LAYERS.index(self.layer) <= LAYERS.index(layer)

    @property
    def requires(self) -> dict[str, Any]:
        """Facts the decoder profile must state (`config`)."""
        return dict(self.config)

    @property
    def uses_dcca(self) -> bool:
        """Whether any step sends a DCC-A packet (address 254), in which
        case the runner draws fresh station and session IDs for it."""
        return any(
            st.send is not None and st.send.packet.split()[0].upper() == "FE"
            for st in self.steps
        )


def _params_in(text: str) -> list[str]:
    return _PARAM.findall(text)


def _step(
    raw: dict[str, Any], decoder: str, where: str, captured: set[str], feature: str
) -> Step:
    """One step, checked; `captured` holds the $ names earlier steps
    capture, which this step may use."""
    exp = raw["expect"]
    example = RunParams.example().values() | {n: "00" for n in captured}
    known = set(PARAM_NAMES) | captured
    for ch in ("ch1", "ch2", "bundled"):
        if ch in exp:
            for name in _params_in(exp[ch]):
                if name not in known or name in CHECK_BYTES:
                    raise ScenarioError(f"{where}.expect.{ch}: unknown ${name}")
            # {BITS} is the whole 48-bit bundled reply; on one channel
            # its sixteen hex digits could never match.
            if ch != "bundled" and "{BITS" in exp[ch]:
                raise ScenarioError(
                    f"{where}.expect.{ch}: {{BITS}} is for bundled only"
                )
            # Compile with placeholder values to catch macro and regex errors.
            compile_pattern(substitute(exp[ch], example), decoder)
    compare = exp.get("compare")
    if compare is not None:
        value = compare["value"]
        width = COMPARE_WHAT[compare["what"]]
        if value.startswith("$"):
            if value[1:] not in known or value[1:] in CHECK_BYTES:
                raise ScenarioError(f"{where}.expect.compare: unknown {value}")
        elif not re.fullmatch(f"[0-9A-F]{{{width}}}", value):
            raise ScenarioError(
                f"{where}.expect.compare: value must be {width} hex digits or a $ name"
            )
    if "power_cut_ms" in raw and "send" not in raw:
        raise ScenarioError(f"{where}: power_cut_ms needs a send")
    uncertainty = None
    if "uncertainty" in raw:
        # A tentative step records which reading a decoder follows; no
        # reading is a fault, so the step cannot be mandatory.
        if raw["level"] == "mandatory":
            raise ScenarioError(f"{where}: an uncertainty step cannot be mandatory")
        u = raw["uncertainty"]
        uncertainty = Uncertainty(u["id"], u["pass"], u.get("miss"))
    send = None
    if "send" in raw:
        for name in _params_in(raw["send"]["packet"]):
            if name not in known:
                raise ScenarioError(f"{where}.send: unknown ${name}")
        send = Send(raw["send"]["packet"], raw["send"].get("repeat", 1))
        try:
            build_packet(send, example)
        except ValueError as e:
            raise ScenarioError(f"{where}.send: {e}") from e
    return Step(
        name=raw["name"],
        send=send,
        capture=raw.get("capture"),
        expect=Expect(
            exp.get("ch1"),
            exp.get("ch2"),
            exp.get("match") == "all",
            exp.get("bundled"),
            compare,
        ),
        cutout_window=raw["cutout_window"],
        cites=tuple(Cite(c["document"], c["clause"], c["item"]) for c in raw["cites"]),
        level=raw["level"],
        note=raw.get("note"),
        always=raw.get("always", False),
        cutouts_after=raw.get("cutouts_after", "address"),
        feature=raw.get("feature", feature),
        power_cut_ms=raw.get("power_cut_ms", 0),
        uncertainty=uncertainty,
        needs=raw.get("needs"),
        unless=raw.get("unless"),
        id=raw["id"],
    )


STEP_ID = re.compile(r"^(?P<prefix>[a-z0-9-]+)-(?P<number>[0-9]{2,3})$")


def load(path: Path) -> Scenario:
    raw = json.loads(path.read_text())
    errors = load_validator().errors(raw)
    if errors:
        raise ScenarioError(f"{path}: " + "; ".join(errors))
    if raw["name"] != path.stem:
        raise ScenarioError(f"{path}: name {raw['name']!r} is not the file name")
    decoder = raw["decoder"]
    for key in raw.get("config", {}):
        if key not in FACT_TYPES:
            raise ScenarioError(f"{path}: config: unknown fact {key!r}")
    captured: set[str] = set()
    optional_captures: set[str] = set()  # names an optional step fills
    built: list[Step] = []
    ids: set[str] = set()
    for i, s in enumerate(raw["steps"]):
        where = f"{path.name} step {i + 1}"
        step = _step(s, decoder, where, captured, raw["feature"])
        # The id is the scenario name and a number: the schema has
        # checked the shape, so only the prefix and uniqueness remain.
        m = STEP_ID.match(step.id)
        if m is None or m["prefix"] != raw["name"]:
            raise ScenarioError(f"{where}: id {step.id!r} is not {raw['name']}-NN")
        if step.id in ids:
            raise ScenarioError(f"{where}: id {step.id!r} is used twice")
        ids.add(step.id)
        if step.needs is not None and step.needs not in [b.name for b in built]:
            raise ScenarioError(f"{where}: needs {step.needs!r}, not an earlier step")
        if step.unless is not None and step.unless not in [b.name for b in built]:
            raise ScenarioError(f"{where}: unless {step.unless!r}, not an earlier step")
        if step.always:
            # An optional step's capture may draw nothing without
            # stopping the scenario, so a restore must not depend on it:
            # the write it puts back would have happened, and the
            # restore would be NOT_RUN for want of the value.
            used = set(_params_in(step.send.packet if step.send else ""))
            for pat in (step.expect.ch1, step.expect.ch2, step.expect.bundled):
                used.update(_params_in(pat or ""))
            lost = sorted(used & optional_captures)
            if lost:
                raise ScenarioError(
                    f"{where}: an always step uses ${lost[0]}, captured by an "
                    "optional step, which may have no value"
                )
        name, kind = step.captures, step.capture_kind
        if name is not None and kind is not None:
            # A cv name again confirms the earlier capture; the other
            # kinds are captured once.
            if name in PARAM_NAMES or (kind != "cv" and name in captured):
                raise ScenarioError(f"{path}: capture name ${name} is taken")
            names = {name + s for s in CAPTURE_SUFFIXES[kind]}
            captured.update(names)
            if step.level == "optional":
                optional_captures.update(names)
        built.append(step)
    steps = tuple(built)
    if steps[0].send is None:
        raise ScenarioError(f"{path}: the first step must send something")
    # A scenario is in scenarios/<standard>/<area>/ (scenario-format.md,
    # "Folders"), so a file cannot be in the set without being placed.
    standard, area = path.parent.parent.name, path.parent.name
    if area not in AREAS.get(standard, ()):
        folders = ", ".join(f"{s}/{a}" for s, areas in AREAS.items() for a in areas)
        raise ScenarioError(f"{path}: must be in an area folder, one of {folders}")
    # A tentative scenario is one whose steps record a reading rather
    # than a verdict, and only such a scenario has an uncertainty step,
    # so that the firm scenarios give verdicts only.
    tentative = [st for st in steps if st.uncertainty is not None]
    if raw["status"] == "tentative" and not tentative:
        raise ScenarioError(f"{path}: a tentative scenario needs an uncertainty step")
    if raw["status"] != "tentative" and tentative:
        raise ScenarioError(
            f"{path}: step {tentative[0].name!r} has an uncertainty, "
            "so the scenario's status must be tentative"
        )
    return Scenario(
        raw["name"],
        raw["description"],
        decoder,
        dict(raw.get("config", {})),
        raw["notes"],
        steps,
        path,
        standard,
        area,
        raw["depth"],
        raw["status"],
        bool(raw.get("slow", False)),
    )


@dataclass(frozen=True)
class RunParams:
    """The values behind the $ names for one scenario run."""

    address: int
    zid: int
    zid2: int
    session: int
    maker: int | None = None  # 12-bit maker code, from --did or a capture
    uid: int | None = None  # 32-bit unique ID
    empty_address: int | None = None  # from the decoder profile
    long_address: int | None = None  # from the decoder profile
    benign_cv: int | None = None  # from the decoder profile
    missing_cv: int | None = None  # from the decoder profile
    # The speed instruction every speed packet uses: by default 128
    # steps, forward, speed 20 (RCN-212 2.3.2); "3F 80" stops.
    speed: str = "3F 95"
    captured: tuple[tuple[str, str], ...] = ()  # values captured by steps

    @staticmethod
    def example() -> RunParams:
        return RunParams(
            3, 0x1234, 0x4321, 0x10, 0x091, 0x01020304, 99, 1234, 105, 1024
        )

    def values(self) -> dict[str, str]:
        out = _address_values(self.address, "")
        out["WISH"] = _wish_bytes(self.address)
        out["SPD"] = self.speed
        # The run address written in the 14-bit form (RCN-211 3), which
        # for a short address names a different decoder: long address 3
        # is not short address 3 (RCN-225, CV29 bit 5).
        a = self.address
        out["AL"] = f"{0xC0 | (a >> 8):02X} {a & 0xFF:02X}"
        if self.empty_address is not None:
            out["E"] = _packet_address(self.empty_address)
        if self.long_address is not None:
            long = _address_values(self.long_address, "L")
            out |= {"L": long["LA"], "LADR1": long["LADR1"]}
            out |= {"LADR2": long["LADR2"], "LAT": long["LAT"]}
            out |= {"LAT00": long["LAT00"], "LAT01": long["LAT01"]}
        if self.benign_cv is not None:
            # RCN-214 2: 1110-KKVV VVVV-VVVV with the CV number less 1;
            # KK = 01 read, 11 write, 10 bit manipulation.
            out["BRD"] = _pom_instruction(0xE4, self.benign_cv)
            out["BWR"] = _pom_instruction(0xEC, self.benign_cv)
            out["BBIT"] = _pom_instruction(0xE8, self.benign_cv)
            # RCN-214 4: the XPOM 24-bit address, CV31 then CV32 then
            # the CV number less 1 within the page; CVs 1 to 1024 lie
            # in CV31 = 0, CV32 = 0 to 3 (RCN-225).
            v = self.benign_cv - 1
            out["BX"] = f"00 {v >> 8:02X} {v & 0xFF:02X}"
        if self.missing_cv is not None:
            out["XRD"] = _pom_instruction(0xE4, self.missing_cv)
        out |= dict(self.captured)
        out["ZID"] = f"{self.zid >> 8:02X} {self.zid & 0xFF:02X}"
        out["ZID2"] = f"{self.zid2 >> 8:02X} {self.zid2 & 0xFF:02X}"
        out["S"] = f"{self.session & 0xFF:02X}"
        for k in range(1, 8):
            out[f"S{k}"] = f"{(self.session + k) & 0xFF:02X}"
        if self.maker is not None and self.uid is not None:
            out["MH"] = f"{self.maker >> 8:X}"
            out["ML"] = f"{self.maker & 0xFF:02X}"
            out["UID"] = " ".join(f"{b:02X}" for b in self.uid.to_bytes(4, "big"))
            # Another decoder's unique ID: every bit of ours inverted.
            other = (self.uid ^ 0xFFFFFFFF).to_bytes(4, "big")
            out["UIDX"] = " ".join(f"{b:02X}" for b in other)
        return out


def _address_values(a: int, prefix: str) -> dict[str, str]:
    """$A, $ADR1, $ADR2, $AT, $AT00 and $AT01 for one vehicle address,
    each name with `prefix` in front."""
    out = {"A": _packet_address(a)}
    if a < 128:
        # RCN-217 Table 11 basic address.
        out |= {"ADR1": "00", "ADR2": f"{a:02X}"}
        # RCN-218 Annex D: A13..A8 = 0x38 for a short address.
        hi, lo = 0x38, a
    else:
        hi, lo = a >> 8, a & 0xFF
        out |= {"ADR1": f"{0x80 | hi:02X}", "ADR2": f"{lo:02X}"}
    # LOGON_ASSIGN address bytes, mode BB in the top two bits
    # (RCN-218 3.6): 11 temporary; 00 and 01 are reserved.
    out["AT"] = f"{0xC0 | hi:02X} {lo:02X}"
    out["AT00"] = f"{hi:02X} {lo:02X}"
    out["AT01"] = f"{0x40 | hi:02X} {lo:02X}"
    return {prefix + k: v for k, v in out.items()}


def _wish_bytes(a: int) -> str:
    """The first two bytes of a ShortInfo reply giving vehicle address
    `a` as the wish address (RCN-218 5.1, Annex D): 1 0 A13..A8, then
    A7..A0, with A13..A8 = 0x38 for a short address. For
    `{BITS:0,16,$WISH}` over the `bundled` string of both channels."""
    hi, lo = (0x38, a) if a < 128 else (a >> 8, a & 0xFF)
    return f"{0x80 | hi:02X} {lo:02X}"


def _pom_instruction(base: int, cv: int) -> str:
    """The two POM instruction bytes for a CV, 1 to 1024."""
    v = cv - 1
    return f"{base | (v >> 8):02X} {v & 0xFF:02X}"


def _packet_address(a: int) -> str:
    """A vehicle address as packet bytes (RCN-211 3): one byte up to
    127, else two with the top bits 11."""
    if a < 128:
        return f"{a:02X}"
    return f"{0xC0 | (a >> 8):02X} {a & 0xFF:02X}"


def substitute(text: str, values: dict[str, str]) -> str:
    """Replace every $ name but $CRC and $CRCX; a missing value is an
    error."""

    def one(m: re.Match[str]) -> str:
        name = m.group(1)
        if name in CHECK_BYTES:
            return m.group(0)
        if name not in values:
            if name in FROM_PROFILE:
                raise ScenarioError(
                    f"${name} needs {FROM_PROFILE[name]} in the decoder profile"
                )
            raise ScenarioError(f"${name} has no value in this run")
        return values[name]

    return _PARAM.sub(one, text)


def build_packet(send: Send, values: dict[str, str]) -> bytes:
    """The packet bytes: substitute the parameters, then $CRC, which
    must be last and is the RCN-218 CRC-8 of the bytes before it, or
    $CRCX, the same with every bit inverted: a CRC that is certainly
    wrong, for testing that the decoder discards the packet."""
    words = substitute(send.packet, values).split()
    check = words[-1] if words and words[-1] in ("$CRC", "$CRCX") else None
    body = words[:-1] if check else words
    if any(w.startswith("$CRC") for w in body):
        raise ScenarioError(f"$CRC must be the last byte: {send.packet!r}")
    data = parse_hex(" ".join(body))
    if check is not None:
        crc = crc8(list(data))
        data += bytes([crc ^ 0xFF if check == "$CRCX" else crc])
    if not 2 <= len(data) <= 15:
        raise ScenarioError(f"packet must be 2 to 15 bytes: {send.packet!r}")
    return data
