"""Offline tests: macros, schema, parameters, verdicts and the runner
loop on a scripted controller.

The replies are modelled on ones the bench recorded from one decoder
on 2026-10-26 to 2026-10-29, used here as well-formed byte strings
with the decoder's unique ID replaced by a made-up one.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import replace
from pathlib import Path
from typing import Any, ClassVar

import pytest
from fake_controller import FakeController, cut

from decoder_railcom import config, runner
from decoder_railcom.code import CODE, crc8
from decoder_railcom.dcc import address_of, hex_text, parse_hex
from decoder_railcom.drivers.base import Cutout
from decoder_railcom.invariants import check
from decoder_railcom.macros import MacroError, compile_pattern, expand
from decoder_railcom.runner import (
    ABSENT,
    DEVIATION,
    ERROR,
    FAIL,
    NO_REPLY,
    NOT_RUN,
    PASS,
    bundle48,
    judge,
    run_scenario,
    vector_lines,
)
from decoder_railcom.scenario import (
    Cite,
    Expect,
    RunParams,
    ScenarioError,
    Send,
    Step,
    Uncertainty,
    build_packet,
    load,
    substitute,
)
from decoder_railcom.schema import load_validator

SCENARIO_DIR = Path(__file__).parents[1] / "scenarios"
SCENARIOS = sorted(SCENARIO_DIR.glob("*/*/*.json"))


def scenario_path(name: str) -> Path:
    """The file of a scenario, in whichever area folder it is."""
    return next(SCENARIO_DIR.glob(f"*/*/{name}.json"))


PARAMS = RunParams(3, 0x1234, 0x4321, 0x40, 0x0AB, 0x12345678, 99, 1234, 105, 1024)
SPEED = bytes.fromhex("033F95")  # loco 3, speed 20 forward: the default $SPD
# The CV28 facts of a decoder as delivered (CV28 = 0x83), for the
# scenarios whose config asks for them.
FACTS = {"cv28_bit2": False, "cv28_bit3": False, "cv28_bit4": False}


@pytest.fixture(autouse=True)
def quick_timeouts(monkeypatch: pytest.MonkeyPatch) -> None:
    """The fake controller never delivers late, so do not wait for it."""
    monkeypatch.setattr(runner, "SEND_TIMEOUT_S", 0.1)
    monkeypatch.setattr(runner, "CUTOUT_TIMEOUT_S", 0.1)
    monkeypatch.setattr(runner, "PER_CUTOUT_S", 0.0)
    # No waiting out the reply time either; the tests of that rule set
    # their own.
    monkeypatch.setattr(runner, "REPLY_TIME_S", 0.0)


@pytest.fixture(autouse=True)
def copies_in_one_send(monkeypatch: pytest.MonkeyPatch) -> None:
    """The fake controllers model a decoder that counts the copies of
    one send, so they are given a step's copies as one call. The idle
    packet the runner puts between copies has its own tests
    (test_send_copies_*), which call the real function."""

    def as_one_send(ctl: Any, packet: bytes, copies: int) -> None:
        ctl.send(packet, copies)

    monkeypatch.setattr(runner, "send_copies", as_one_send)


SEND_COPIES = runner.send_copies


def test_send_copies_puts_an_idle_between_copies() -> None:
    ctl = FakeController({})
    pom = bytes.fromhex("03EC0607")
    SEND_COPIES(ctl, pom, 3)
    idle = (runner.IDLE_PACKET, 1)
    assert ctl.sent == [(pom, 1), idle, (pom, 1), idle, (pom, 1)]


def test_send_copies_of_one_packet_adds_nothing() -> None:
    ctl = FakeController({})
    SEND_COPIES(ctl, bytes.fromhex("033F95"), 1)
    assert ctl.sent == [(bytes.fromhex("033F95"), 1)]


def test_send_copies_leaves_dcc_a_back_to_back() -> None:
    ctl = FakeController({})
    logon = bytes.fromhex("FEFC1234")
    SEND_COPIES(ctl, logon, 10)
    assert ctl.sent == [(logon, 10)]


def test_send_copies_spaces_broadcast_and_long_addresses() -> None:
    ctl = FakeController({})
    idle = (runner.IDLE_PACKET, 1)
    for packet in (bytes.fromhex("0080"), bytes.fromhex("C4D23F95")):
        ctl.sent.clear()
        SEND_COPIES(ctl, packet, 2)
        assert ctl.sent == [(packet, 1), idle, (packet, 1)]


def full(pattern: str, text: str, decoder: str = "vehicle") -> bool:
    return compile_pattern(pattern, decoder).fullmatch(text) is not None


def test_code_table_and_crc() -> None:
    assert len(set(CODE)) == 64
    # SELECT Read ShortInfo as sent on 2026-10-26, CRC BA.
    assert crc8([0xFE, 0xD0, 0xAB, 0x12, 0x34, 0x56, 0x78, 0xFF]) == 0x77


def test_ack_nack_code() -> None:
    assert full("{ACK}{ACK}", "0FF0")
    assert not full("{ACK}", "3C")
    assert full("{NACK}{6}", "3C" * 6)
    assert not full("{NACK}{2}", "3CC")
    assert full("{CODE}{2}", "A3AC")
    assert not full("{CODE}", "0F")  # an ACK is not a data code


def test_sym_address_halves() -> None:
    # Loco 3: ADR1 = ID 1 data 0 -> A3 AC; ADR2 = ID 2 data 3 -> 99 A5.
    assert full("{SYM:1,00}", "A3AC")
    assert full("{SYM:2,03}", "99A5")
    assert not full("{SYM:2,04}", "99A5")
    assert full("{SYM:2,*}", "99A5")


def test_sym_dcca_replies() -> None:
    assert full("{SYM:15,*}", "2D93")  # ID15 channel 1
    assert full("{SYM:13,*}", "1BAC")  # ID13 channel 1
    assert full("{SYM:8,*}", "56AC")  # ShortInfo, byte 0 = 0x80


def test_dyn() -> None:
    # Speed packet reply 5A745C 5A99AC: two DYN datagrams.
    assert full("(?:{DYN:*}){1,2}", "5A745C5A99AC")
    assert full("{DYN:27}{DYN:0}", "5A745C5A99AC")
    assert not full("{DYN:1}{DYN:0}", "5A745C5A99AC")


def test_dg_frames_datagrams() -> None:
    # Bench, 2026-10-29: 59A5D2 is one DYN datagram; byte-aligned, its
    # A5D2 would read as an ID 0 and pass a POM step falsely.
    pom = "{DG}*{SYM:0,*}{DG}*"
    assert not full(pom, "59A5D25A99AC")
    assert not full(pom, "0FF0")
    assert full(pom, "A9B4")  # ID 0, CV8 = 145
    assert full(pom, "A9B459A5D2")
    assert full(pom, "5A745C5A99ACA9B4")
    assert full("{DG}", "0F") and full("{DG}", "3C")
    assert full("{DG}", "56ACACACACAC")  # ID 8, six symbols
    assert not full("{DG}", "56AC")  # ID 8 cut short
    # Accessory: ID 4 STAT1 is two symbols; ID 1 is not an accessory ID;
    # ID 3 STAT4 is two symbols (RCN-217 6.4), not Table 7's six.
    assert full("{DG}", "B2AC", "accessory")
    assert not full("{DG}", "A3AC", "accessory")
    assert full("{DG}", "8EAC", "accessory")
    assert not full("{DG}", "8EACACACACAC", "accessory")


def test_regex_quantifiers_left_alone() -> None:
    assert expand("{NACK}{2}") == "(?:3C){2}"


@pytest.mark.parametrize("bad", ["{FOO}", "{SYM:16,00}", "{SYM:1,0}", "{DYN:64}"])
def test_bad_macros(bad: str) -> None:
    with pytest.raises(MacroError):
        expand(bad)


@pytest.mark.parametrize("path", SCENARIOS, ids=lambda p: p.stem)
def test_scenarios_load(path: Path) -> None:
    load(path)


def test_scenario_count_matches_docs_and_no_controller_text() -> None:
    # docs/scenarios.md has one table heading per area folder with its
    # count; keep the two in step when a scenario is added.
    from decoder_railcom.scenario import AREAS

    listing = (SCENARIO_DIR.parent / "docs" / "scenarios.md").read_text()
    per_area = re.findall(
        r"^### `(rcn-\d+)/([a-z0-9-]+)/` \((\d+) scenarios?\)", listing, re.MULTILINE
    )
    assert [(s, a) for s, a, _ in per_area] == [
        (s, a) for s, areas in AREAS.items() for a in areas
    ], "docs/scenarios.md area headings not the area folders in order"
    assert len(SCENARIOS) == sum(int(n) for _, _, n in per_area)
    for standard, area, n in per_area:
        assert len(list((SCENARIO_DIR / standard / area).glob("*.json"))) == int(n)
    for path in SCENARIOS:
        # A scenario names no command station, so no DCC-EX command.
        assert "<" not in path.read_text(), path


def test_schema_rejects() -> None:
    v = load_validator()
    assert v.errors({"name": "x"})  # missing fields
    good = {
        "name": "x",
        "description": "d",
        "feature": "ch1",
        "depth": "light",
        "status": "firm",
        "decoder": "vehicle",
        "notes": "n",
        "steps": [
            {
                "id": "x-01",
                "name": "s",
                "send": {"packet": "$A 3F 95"},
                "expect": {"ch1": ""},
                "cutout_window": 1,
                "level": "mandatory",
                "cites": [
                    {"document": "RCN-217 2025-11-24", "clause": "5.2", "item": "i"}
                ],
            }
        ],
    }
    assert v.errors(good) == []
    good["steps"][0]["level"] = "maybe"  # type: ignore[index]
    assert v.errors(good)
    good["steps"][0]["level"] = "mandatory"  # type: ignore[index]
    good["steps"][0]["send"] = "<M 1 03 3F 95>"  # type: ignore[index]
    assert v.errors(good)
    good["steps"][0]["send"] = {"packet": "$A 3F 95"}  # type: ignore[index]
    assert v.errors(good) == []
    # The id is required and shaped name-NN; the loader checks the name.
    for bad in ("x", "x-1", "x-0001", "X-01", "x_01", "x-01 "):
        good["steps"][0]["id"] = bad  # type: ignore[index]
        assert v.errors(good), bad
    del good["steps"][0]["id"]  # type: ignore[attr-defined]
    assert v.errors(good)


def test_step_id_rule(tmp_path: Path) -> None:
    cite = [{"document": "RCN-217 2025-11-24", "clause": "5.2", "item": "i"}]
    base = {
        "send": {"packet": "$A 3F 95"},
        "expect": {"ch1": ""},
        "cutout_window": 1,
        "cites": cite,
        "level": "mandatory",
    }
    steps: list[dict[str, object]] = [
        {"id": "t-id-01", "name": "a", **base},
        {"id": "t-id-07", "name": "a", **base},  # a gap and a repeated name
    ]
    sc = load(_write_scenario(tmp_path / "t-id.json", steps))
    assert [s.id for s in sc.steps] == ["t-id-01", "t-id-07"]
    steps[1]["id"] = "t-id-01"
    with pytest.raises(ScenarioError, match="'t-id-01' is used twice"):
        load(_write_scenario(tmp_path / "t-id.json", steps))
    steps[1]["id"] = "other-02"
    with pytest.raises(ScenarioError, match="'other-02' is not t-id-NN"):
        load(_write_scenario(tmp_path / "t-id.json", steps))
    steps[1]["id"] = "t-id-x-02"  # a longer prefix is not the name either
    with pytest.raises(ScenarioError, match="is not t-id-NN"):
        load(_write_scenario(tmp_path / "t-id.json", steps))


@pytest.mark.parametrize("path", SCENARIOS, ids=lambda p: p.stem)
def test_every_step_has_a_unique_id(path: Path) -> None:
    raw = json.loads(path.read_text())
    ids = [s["id"] for s in raw["steps"]]
    assert len(set(ids)) == len(ids)
    assert all(re.fullmatch(rf"{re.escape(raw['name'])}-[0-9]{{2,3}}", i) for i in ids)


def test_dcc_helpers() -> None:
    assert address_of(bytes.fromhex("03E40700")) == 3
    assert address_of(bytes.fromhex("81F9")) == 0x81
    assert address_of(bytes.fromhex("C12CE40700")) == 300
    assert address_of(bytes.fromhex("FEFF123440")) == 254
    assert parse_hex("03 e4 07") == b"\x03\xe4\x07"
    with pytest.raises(ValueError):
        parse_hex("3 E4")
    assert hex_text(b"\x03\xe4") == "03E4"


def test_parameters_and_crc() -> None:
    vals = PARAMS.values()
    assert substitute("FE FF $ZID $S2", vals) == "FE FF 12 34 42"
    # LOGON_ASSIGN for the made-up decoder ID 0AB:12345678, CRC 0B.
    pkt = build_packet(Send("FE E$MH $ML $UID $AT $CRC", 1), vals)
    assert hex_text(pkt) == "FEE0AB12345678F8030B"
    assert hex_text(build_packet(Send("$A 3F 95", 2), vals)) == "033F95"
    long = RunParams(300, 1, 2, 3).values()
    assert long["A"] == "C1 2C" and long["ADR1"] == "81" and long["ADR2"] == "2C"


def _step(
    ch1: str | None,
    ch2: str | None,
    level: str = "mandatory",
    match_all: bool = False,
) -> Step:
    return Step(
        "s",
        None,
        None,
        Expect(ch1, ch2, match_all),
        3,
        (Cite("RCN-217 2025-11-24", "5.2", "i"),),
        level,
        None,
    )


def test_judge_verdicts() -> None:
    vals = PARAMS.values()
    window = [cut(SPEED), cut(SPEED, "99A5", "5A745C5A99AC")]
    res = judge(_step("{SYM:2,$ADR2}", "(?:{DYN:*}){1,2}"), vals, window, "vehicle")
    assert res.verdict == PASS and res.matched is window[1]
    assert judge(_step("{SYM:1,00}", None), vals, window, "vehicle").verdict == FAIL
    adv = judge(_step("{SYM:1,00}", None, "advisory"), vals, window, "vehicle")
    assert adv.verdict == DEVIATION
    silent = [cut(SPEED), cut(SPEED)]
    assert judge(_step(None, "{ACK}{ACK}"), vals, silent, "vehicle").verdict == NO_REPLY
    both_empty = _step("", "", match_all=True)
    assert judge(both_empty, vals, silent, "vehicle").verdict == PASS
    assert judge(both_empty, vals, window, "vehicle").verdict == FAIL
    assert judge(_step(None, "{ACK}"), vals, [], "vehicle").verdict == NO_REPLY


def test_bundle48_id15() -> None:
    n = bundle48(cut(b"\xfe", "2D93", "D8B88DA66336"))
    assert n is not None and n >> 44 == 15
    assert (n >> 32) & 0xFFF == 0x0AB and n & 0xFFFFFFFF == 0x12345678


def test_no_stray_param_names() -> None:
    for path in SCENARIOS:
        text = path.read_text()
        captured = re.findall(r'"(?:cv|xpom|state):([A-Z0-9]+)"', text)
        for name in re.findall(r"\$([A-Z][A-Z0-9]*)", text):
            known = name in PARAMS.values() or name in ("CRC", "CRCX")
            assert known or any(name.startswith(c) for c in captured), name


# -- the runner loop on the scripted controller --

# The decoder's replies, in turn, to the speed packets the runner sends
# to fill a window: the address in channel 1 and DYN in channel 2.
SPEED_ANSWERS = [
    cut(SPEED, "A3AC", "5AAC9A5A99AC"),
    cut(SPEED, "99A5", "5A745C5A99AC"),
]


def decoder_script(params: RunParams) -> dict[bytes, list[Cutout]]:
    """Replies modelled on one decoder's, keyed by the packet sent. The
    ID15 carries the made-up decoder ID 0AB:12345678."""
    v = params.values()

    def pk(text: str) -> bytes:
        return build_packet(Send(text, 1), v)

    enable = pk("FE FF $ZID $S")
    assign = pk("FE E$MH $ML $UID $AT $CRC")
    return {
        pk("$A 3F 95"): [cut(SPEED, "A3AC", "59A5D2")],
        pk("$A E4 07 00"): [
            cut(pk("$A E4 07 00"), "A3AC", "0FF0"),
            cut(SPEED, "99A5", "A9B4"),
        ],
        pk("$A E4 06 00"): [
            cut(pk("$A E4 06 00"), "99A5", "0FF0"),
            cut(SPEED, "A3AC", "ACA6"),
        ],
        # CV17 = 0xC0, CV18 = 0x80, CV29 = 14, as read on 2026-10-29.
        pk("$A E4 10 00"): [cut(pk("$A E4 10 00"), "A3AC", "A5AC")],
        pk("$A E4 11 00"): [cut(pk("$A E4 11 00"), "99A5", "A9AC")],
        pk("$A E4 1C 00"): [cut(pk("$A E4 1C 00"), "A3AC", "AC8B")],
        pk("FE FE $ZID $S"): [cut(pk("FE FE $ZID $S"))],
        enable: [cut(enable, "2D93", "D8B88DA66336")],
        pk("FE D$MH $ML $UID FF $CRC"): [
            cut(pk("FE D$MH $ML $UID FF $CRC"), "56AC", "8EACACACAAA5")
        ],
        assign: [cut(assign, "1BAC", "ACACACACAA55")],
    }


def test_run_logon_enable_scenario_end_to_end() -> None:
    sc = load(scenario_path("dcca-logon-enable"))
    # The run has no decoder ID until the ID15 step captures it.
    start = RunParams(3, 0x1234, 0x4321, 0x40)
    ctl = FakeController(decoder_script(PARAMS), SPEED_ANSWERS)
    results = run_scenario(ctl, sc, start)
    assert [r.verdict for r in results] == [PASS, PASS, PASS]
    assert ctl.sent[-1] == (bytes.fromhex("FEE0AB12345678F8030B"), 1)
    raw = vector_lines({"date": "d", "decoder": {}}, sc.name, results)
    assert all("<" not in ln for ln in raw)
    last = json.loads(raw[-1])
    assert last["request"] == "FEE0AB12345678F8030B" and last["matched"]
    # The step id travels into the results and every vectors line.
    assert last["id"] == "dcca-logon-enable-03"
    assert runner.step_json(results[0])["id"] == "dcca-logon-enable-01"


def test_run_pom_read_late_value_and_watching_step() -> None:
    sc = load(scenario_path("pom-read"))
    ctl = FakeController(decoder_script(PARAMS), SPEED_ANSWERS)
    results = run_scenario(ctl, sc, PARAMS)
    assert [r.verdict for r in results] == [PASS] * 5
    # The value came in the cutout of a fed speed packet, not the POM's.
    assert results[0].matched is not None and results[0].matched.packet == SPEED
    assert results[1].matched is not None and results[1].matched.packet == SPEED
    # speed-dyn's second step only watches.
    dyn = run_scenario(
        FakeController(decoder_script(PARAMS), SPEED_ANSWERS),
        load(scenario_path("speed-dyn")),
        PARAMS,
        FACTS,
    )
    assert dyn[1].sent is None and dyn[1].verdict == PASS


def test_run_error_and_not_run() -> None:
    sc = load(scenario_path("dcca-logon-enable"))
    enable = build_packet(Send("FE FF $ZID $S", 1), PARAMS.values())
    ctl = FakeController(decoder_script(PARAMS), SPEED_ANSWERS, refuse={enable})
    results = run_scenario(ctl, sc, PARAMS)
    assert [r.verdict for r in results] == [PASS, ERROR, NOT_RUN]


def test_run_packet_never_sent() -> None:
    sc = load(scenario_path("speed-dyn"))
    other = [cut(bytes.fromhex("053F95"), "A3AC", "59A5D2")]  # loco 5 only
    ctl = FakeController({SPEED: []}, other)  # the send leaves no cutout
    results = run_scenario(ctl, sc, PARAMS, FACTS)
    assert results[0].verdict == ERROR and "reported no cutout" in results[0].detail


# -- configuration, new parameters, bundled patterns, invariants --


def test_config_profiles(tmp_path: Path) -> None:
    path = tmp_path / "decoder-railcom.toml"
    path.write_text(
        '[controller]\nhost = "10.0.0.1"\n'
        "[decoder.a]\naddress = 5\nempty_address = 99\ncv28_bit4 = false\n"
        "[decoder.b]\naddress = 6\n"
    )
    with pytest.raises(config.ConfigError, match="several decoder profiles"):
        config.load(path, None)
    cfg = config.load(path, "a")
    # The default port is the test-station protocol's.
    assert cfg.controller.host == "10.0.0.1" and cfg.controller.port == 2561
    assert cfg.decoder.address == 5 and cfg.decoder.empty_address == 99
    assert cfg.decoder.facts == {"cv28_bit4": False}
    path.write_text("[decoder.a]\naddress = true\n")
    with pytest.raises(config.ConfigError, match="expected int"):
        config.load(path, None)
    path.write_text("[controller]\ncv28_bit4 = false\n")
    with pytest.raises(config.ConfigError, match="unknown key"):
        config.load(path, None)
    example = Path(__file__).parents[1] / "decoder-railcom.example.toml"
    assert config.load(example, None).decoder.name == "example"


def test_the_retired_driver_and_the_drive_setting_are_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from decoder_railcom.drivers import DRIVERS, ControllerError, open_controller

    assert "dccex-tcp" not in DRIVERS
    with pytest.raises(ControllerError, match="unknown controller"):
        open_controller("dccex-tcp", "127.0.0.1", 2560)
    one = str(scenario_path("pom-read"))
    # In the configuration file: an unknown driver, and drive an unknown key.
    path = tmp_path / "decoder-railcom.toml"
    path.write_text('[controller]\ndriver = "dccex-tcp"\nhost = "10.0.0.1"\n')
    assert runner.main(["--config", str(path), one]) == 2
    assert "unknown driver 'dccex-tcp'" in capsys.readouterr().err
    path.write_text('[controller]\ndrive = "3:20"\n')
    with pytest.raises(config.ConfigError, match="unknown key 'drive'"):
        config.load(path, None)
    # On the command line: neither the driver nor the option exists.
    for argv in (["--controller", "dccex-tcp", one], ["--drive", "3:20", one]):
        with pytest.raises(SystemExit) as stop:
            runner.main(argv)
        assert stop.value.code == 2


def test_assign_mode_and_empty_address_parameters() -> None:
    vals = RunParams(3, 1, 2, 3, empty_address=99).values()
    assert vals["AT"] == "F8 03" and vals["AT00"] == "38 03"
    assert vals["AT01"] == "78 03" and vals["E"] == "63"
    long = RunParams(300, 1, 2, 3, empty_address=1000).values()
    assert long["AT"] == "C1 2C" and long["AT00"] == "01 2C"
    assert long["E"] == "C3 E8"


def test_bundled_pattern() -> None:
    step = Step(
        "s",
        None,
        None,
        Expect(None, None, False, "{ACK}{8}|{NACK}{8}"),
        1,
        (Cite("RCN-218 2026-07-27", "3.3", "i"),),
        "advisory",
        None,
    )
    vals = PARAMS.values()
    acks = [cut(b"\xfe", "0F0F", "0F0F0F0F0F0F")]
    mixed = [cut(b"\xfe", "0F0F", "3C3C3C3C3C3C")]
    assert judge(step, vals, acks, "vehicle").verdict == PASS
    assert judge(step, vals, mixed, "vehicle").verdict == DEVIATION


def test_invariants_pass_real_replies() -> None:
    good = [
        *SPEED_ANSWERS,
        cut(SPEED, "A3AC", "59A5D2"),
        cut(SPEED, "99A5", "A9B4"),
        cut(bytes.fromhex("03E40700"), "99A5", "0FF0"),
        cut(bytes.fromhex("FEFF123440"), "2D93", "D8B88DA66336"),
        cut(bytes.fromhex("FEFF123440")),
    ]
    for c in good:
        assert check(c) == [], c


@pytest.mark.parametrize(
    ("c", "rule"),
    [
        (cut(SPEED, "0F0F"), "R217-10"),  # ACK in channel 1
        (cut(SPEED, "A3"), "R217-10"),  # half a datagram
        (cut(SPEED, "B2AC"), "R217-10"),  # ID 4 in channel 1
        (cut(SPEED, "", "E1"), "R217-06"),  # reserved code
        (cut(SPEED, "", "FF"), "R217-05"),  # not a 4/8 code
        (cut(SPEED, "", "0FA9B4"), "R217-12"),  # data after an ACK
        (cut(SPEED, "", "59A5D2A9B4"), "R217-13"),  # DYN before POM
        (cut(SPEED, "", "72AC"), "R217-20"),  # ID 5 is not a vehicle ID
        (cut(SPEED, "", "59A5"), "R217-11"),  # DYN cut short
        (cut(SPEED, "", "A9B43C"), "R217-11"),  # NACK after data
        (cut(bytes.fromhex("FEFF123440"), "2D93"), "R218-04"),  # half a bundle
        (cut(SPEED, "", "A3AC"), "R217-21"),  # ID 1 in channel 2 after a speed packet
        (cut(SPEED, "", "8EACAC"), "R217-21"),  # ID 3 without an XF1 off
        (cut(SPEED, "", "59A565"), "R217-57"),  # DYN subindex 24, reserved
    ],
)
def test_invariant_findings(c: Cutout, rule: str) -> None:
    assert [f.rule for f in check(c)] == [rule]


def test_context_rules_allow_their_commands() -> None:
    xf1 = bytes.fromhex("03DD01")
    assert check(cut(xf1, "A3AC", "8EACAC")) == []  # ID 3 after XF1 off
    long_xf1 = bytes.fromhex("C4D2DD01")
    assert check(cut(long_xf1, "9CA3", "8EACAC")) == []  # ADR1 of 1234 is 0x84
    assert check(cut(SPEED, "", "59A5D2")) == []  # DYN 27, assigned
    assert check(cut(SPEED, "", "5A745C")) == []  # DYN 0


def test_xpom_and_state_values_and_compare() -> None:
    # XPOM reply ID 8 with CV1..4 = 03 00 00 00: 36 bits, six symbols
    # (RCN-217 Table 3), the identifier in the top four.
    bits = (8 << 32) | 0x03000000
    syms = [CODE[(bits >> (30 - 6 * k)) & 0x3F] for k in range(6)]
    text = bytes(syms).hex().upper()
    xpom = bytes.fromhex(text)
    assert runner.xpom_value(xpom) == bytes.fromhex("03000000")
    assert runner.xpom_value(bytes.fromhex("A9B4")) is None
    # ID13: flags 0x05, changecount 0x123, capabilities 0, CRC.
    body = bytes.fromhex("D051230000")
    id13 = body + bytes([crc8(list(body))])
    c = cut(bytes.fromhex("FEE0"), *_bundle(id13))
    assert runner.state_value(c) == (0x05, 0x123)
    vals = {"C1C": "122", "C1F": "05"}
    assert runner.compare_fits(
        c, {"what": "changecount", "op": "gt", "value": "$C1C"}, vals
    )
    assert not runner.compare_fits(
        c, {"what": "changecount", "op": "lt", "value": "$C1C"}, vals
    )
    assert runner.compare_fits(
        c, {"what": "changeflags", "op": "bits_set", "value": "01"}, vals
    )
    assert runner.compare_fits(
        c, {"what": "changeflags", "op": "bits_clear", "value": "FA"}, vals
    )
    assert not runner.compare_fits(
        c, {"what": "changeflags", "op": "bits_clear", "value": "01"}, vals
    )
    assert runner.compare_fits(
        c, {"what": "changeflags", "op": "eq", "value": "$C1F"}, vals
    )
    pom = cut(SPEED, "", "A9B4")  # 145
    assert runner.compare_fits(pom, {"what": "pom", "op": "ne", "value": "00"}, vals)
    silent = cut(SPEED)  # no value to decode: never fits
    assert not runner.compare_fits(
        silent, {"what": "pom", "op": "ne", "value": "00"}, vals
    )
    assert runner.captured_values("state", "C1", c) == {"C1F": "05", "C1C": "123"}
    got = runner.captured_values("xpom", "X", cut(SPEED, "", text))
    assert got == {"X": "03 00 00 00", "X0": "03", "X1": "00", "X2": "00", "X3": "00"}


def test_new_parameters() -> None:
    vals = PARAMS.values()
    assert vals["AL"] == "C0 03" and vals["BX"] == "00 00 68"  # CV105
    assert RunParams(300, 1, 2, 3, benign_cv=300).values()["BX"] == "00 01 2B"


def _write_scenario(
    path: Path,
    steps: list[dict[str, object]],
    folder: str = "rcn-218/logon",
    status: str = "firm",
) -> Path:
    # A test that builds steps by hand gets ids seeded in file order,
    # as a real file has; a test of the id rule sets them itself.
    steps = [
        {"id": f"{path.stem}-{i:02d}", **s} if "id" not in s else s
        for i, s in enumerate(steps, start=1)
    ]
    doc = {
        "name": path.stem,
        "description": "d",
        "feature": "dcca",
        "depth": "light",
        "status": status,
        "decoder": "vehicle",
        "notes": "n",
        "steps": steps,
    }
    # A scenario loads only from a standard/area folder.
    path = path.parent / folder / path.name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc))
    return path


def test_run_state_capture_and_compare(tmp_path: Path) -> None:
    cite = [{"document": "RCN-218 2026-07-27", "clause": "4.2", "item": "i"}]
    id13 = {"ch1": "{SYM:13,*}", "ch2": "{CODE}{6}"}
    steps: list[dict[str, object]] = [
        {
            "name": "logon",
            "send": {"packet": "FE FF $ZID $S"},
            "capture": "did",
            "expect": {"ch1": "{SYM:15,*}", "ch2": "{CODE}{6}"},
            "cutout_window": 1,
            "cites": cite,
            "level": "mandatory",
        },
        {
            "name": "assign: capture the state",
            "send": {"packet": "FE E$MH $ML $UID $AT $CRC"},
            "capture": "state:C1",
            "expect": id13,
            "cutout_window": 1,
            "cites": cite,
            "level": "mandatory",
        },
        {
            "name": "assign again: changecount rose",
            "send": {"packet": "FE E$MH $ML $UID $AT $CRC"},
            "expect": {
                **id13,
                "compare": {"what": "changecount", "op": "gt", "value": "$C1C"},
            },
            "cutout_window": 1,
            "cites": cite,
            "level": "advisory",
        },
    ]
    sc = load(_write_scenario(tmp_path / "t-state.json", steps))

    class Counting(FakeController):
        count = 0

        def send(self, packet: bytes, repeat: int) -> None:
            if packet[:2] == b"\xfe\xe0":
                body = bytes.fromhex("D0") + bytes([0, self.count, 0, 0])
                reply = body + bytes([crc8(list(body))])
                self.script[packet] = [cut(packet, *_bundle(reply))]
                self.count += 1
            super().send(packet, repeat)

    ctl = Counting(decoder_script(PARAMS), SPEED_ANSWERS)
    results = run_scenario(ctl, sc, RunParams(3, 0x1234, 0x4321, 0x40))
    assert [r.verdict for r in results] == [PASS, PASS, PASS]
    assert results[1].detail == "captured $C1F = 00, $C1C = 000"

    # A counter that never moves: the advisory compare deviates.
    class Stuck(Counting):
        def send(self, packet: bytes, repeat: int) -> None:
            self.count = 0
            super().send(packet, repeat)

    stuck = Stuck(decoder_script(PARAMS), SPEED_ANSWERS)
    results = run_scenario(stuck, sc, RunParams(3, 0x1234, 0x4321, 0x40))
    assert [r.verdict for r in results] == [PASS, PASS, DEVIATION]


def test_compare_value_checked_at_load(tmp_path: Path) -> None:
    cite = [{"document": "RCN-217 2025-11-24", "clause": "5.1", "item": "i"}]
    step = {
        "name": "s",
        "send": {"packet": "$A E4 07 00"},
        "expect": {"compare": {"what": "pom", "op": "eq", "value": "$NOPE"}},
        "cutout_window": 1,
        "cites": cite,
        "level": "mandatory",
    }
    with pytest.raises(ValueError, match="unknown"):
        load(_write_scenario(tmp_path / "t-cmp.json", [step]))
    step["expect"] = {"compare": {"what": "changecount", "op": "eq", "value": "12"}}
    with pytest.raises(ValueError, match="3 hex digits"):
        load(_write_scenario(tmp_path / "t-cmp.json", [step]))


def test_run_new_dcca_scenario_end_to_end() -> None:
    sc = load(scenario_path("dcca-foreign-uid"))
    ctl = FakeController(decoder_script(PARAMS), SPEED_ANSWERS)
    start = RunParams(3, 0x1234, 0x4321, 0x40, long_address=1234)
    results = run_scenario(ctl, sc, start)
    assert [r.verdict for r in results] == [PASS] * 5
    assert all(not r.findings for r in results)


def test_run_needs_profile_value_and_fact() -> None:
    sc = load(scenario_path("empty-address"))
    ctl = FakeController(decoder_script(PARAMS), SPEED_ANSWERS)
    no_fact = run_scenario(ctl, sc, PARAMS, {})
    assert [r.verdict for r in no_fact] == [NOT_RUN, NOT_RUN]
    assert "cv28_bit2" in no_fact[0].detail
    no_e = replace(PARAMS, empty_address=None)
    no_value = run_scenario(ctl, sc, no_e, {"cv28_bit2": False})
    assert no_value[0].verdict == NOT_RUN and "empty_address" in no_value[0].detail
    params = PARAMS
    other = bytes.fromhex("633F95")
    script = {other: [cut(other, "99A5")]}
    ctl = FakeController(script, SPEED_ANSWERS)
    ok = run_scenario(ctl, sc, params, {"cv28_bit2": False})
    assert [r.verdict for r in ok] == [PASS, PASS]


def test_wrong_crc_and_long_address_parameters() -> None:
    vals = PARAMS.values()
    good = build_packet(Send("FE D$MH $ML $UID FF $CRC", 1), vals)
    bad = build_packet(Send("FE D$MH $ML $UID FF $CRCX", 1), vals)
    assert (
        hex_text(good) == "FED0AB12345678FF77"
    )  # SELECT Read ShortInfo for the made-up ID
    assert bad[:-1] == good[:-1] and bad[-1] == good[-1] ^ 0xFF
    with pytest.raises(ValueError, match="last byte"):
        build_packet(Send("FE $CRC 00", 1), vals)
    # 1234 = 0x04D2: packet C4 D2, ADR1 0x84, ADR2 0xD2, assign C4 D2.
    assert vals["L"] == "C4 D2" and vals["LAT"] == "C4 D2"
    assert vals["LADR1"] == "84" and vals["LADR2"] == "D2"


def test_long_address_range(tmp_path: Path) -> None:
    path = tmp_path / "c.toml"
    path.write_text("[decoder.a]\nlong_address = 100\n")
    with pytest.raises(config.ConfigError, match=r"128\.\.10239"):
        config.load(path, None)


def test_run_bad_crc_scenario_end_to_end() -> None:
    sc = load(scenario_path("dcca-bad-crc"))
    ctl = FakeController(decoder_script(PARAMS), SPEED_ANSWERS)
    start = RunParams(3, 0x1234, 0x4321, 0x40, long_address=1234)
    results = run_scenario(ctl, sc, start)
    assert [r.verdict for r in results] == [PASS] * 6
    # The bad-CRC assign names the long address and is sent with its
    # CRC inverted; the speed packet to that address then draws nothing.
    bad = ctl.sent[3][0]
    assert bad[:2] == b"\xfe\xe0" and bad[-3:-1] == b"\xc4\xd2"
    assert ctl.sent[4] == (bytes.fromhex("C4D23F95"), 2)


def test_run_reserved_commands_end_to_end() -> None:
    sc = load(scenario_path("dcca-reserved-commands"))
    ctl = FakeController(decoder_script(PARAMS), SPEED_ANSWERS)
    results = run_scenario(ctl, sc, RunParams(3, 0x1234, 0x4321, 0x40))
    assert [r.verdict for r in results] == [PASS] * 9
    assert ctl.sent[4] == (bytes.fromhex("FEC0"), 1)


class LogonController(FakeController):
    """A decoder that logs on once, answers the changeflag clear with
    eight NACKs until it is assigned and with ID13 afterwards, as one
    decoder did (2026-10-30, U-13)."""

    selected = False
    assigned = False

    def send(self, packet: bytes, repeat: int) -> None:
        enable = build_packet(Send("FE FF $ZID $S", 1), PARAMS.values())
        if packet == enable and self.selected:
            self.script[enable] = [cut(enable)]
        if packet[:2] == b"\xfe\xd0" and packet[-3:-1] == b"\xfb\xff":
            reply = ("1BAC", "ACACACACAA55") if self.assigned else ("3C3C", "3C" * 6)
            self.script[packet] = [cut(packet, *reply)]
        if packet[:2] == b"\xfe\xd0":
            self.selected = True
        if packet[:2] == b"\xfe\xe0":
            self.assigned = True
        super().send(packet, repeat)


def test_run_select_shortinfo_clear_before_and_after_assign() -> None:
    sc = load(scenario_path("dcca-select-shortinfo"))
    ctl = LogonController(decoder_script(PARAMS), SPEED_ANSWERS)
    results = run_scenario(ctl, sc, RunParams(3, 0x1234, 0x4321, 0x40))
    verdicts = [r.verdict for r in results]
    # One decoder's ShortInfo gives long address 3 as its wish, not short
    # 3, so the wish step deviates; the clear after the assign passes
    # (the clear before one is dcca-clear-before-assign).
    assert verdicts == [PASS, PASS, DEVIATION, PASS, PASS, PASS]
    assert results[5].step.level == "mandatory"


def test_run_basic_accessory_with_stat1() -> None:
    sc = load(scenario_path("basic-accessory"))
    on, off = bytes.fromhex("81F9"), bytes.fromhex("81F1")
    # STAT1 (ID 4) as the acknowledgement of the first command, a bare
    # ACK for the second: both are whole channel 2 replies.
    script = {on: [cut(on, "", "B2AC")], off: [cut(off, "", "0F")]}
    results = run_scenario(FakeController(script, SPEED_ANSWERS), sc, PARAMS)
    assert [r.verdict for r in results] == [PASS, PASS, PASS]
    assert all(not r.findings for r in results)


def test_whole_datagram_acknowledgements() -> None:
    # speed-dyn: an acknowledgement is whole datagrams or ACKs, never a
    # cut-short one; DYN may be followed by ACK fill (RCN-217 3).
    assert full("{DG}+", "0F") and full("{DG}+", "59A5D25A99AC")
    assert not full("{DG}+", "59A5")  # DYN cut short
    assert full("(?:{DYN:*}){1,2}{ACK}*", "59A5D20F")
    assert not full("(?:{DYN:*}){1,2}{ACK}*", "0F59A5D2")


def _bundle(data: bytes) -> tuple[str, str]:
    """Six bytes as the eight code bytes of a bundled reply."""
    n = int.from_bytes(data, "big")
    syms = [CODE[(n >> (42 - 6 * k)) & 0x3F] for k in range(8)]
    text = bytes(syms).hex().upper()
    return text[:4], text[4:]


def test_dcca_reply_crc_and_reserved_bits() -> None:
    assign = bytes.fromhex("FEE0AB12345678F8030B")
    select = bytes.fromhex("FED0AB12345678FF77")
    # The bench replies of 2026-10-29: CRC right, reserved bits clear.
    assert check(cut(select, "56AC", "8EACACACAAA5")) == []
    assert check(cut(assign, "1BAC", "ACACACACAA55")) == []
    assert _bundle(bytes.fromhex("D0000000005E")) == ("1BAC", "ACACACACAA55")

    def rules(packet: bytes, six: str) -> list[str]:
        return [f.rule for f in check(cut(packet, *_bundle(bytes.fromhex(six))))]

    assert rules(assign, "D0000000005F") == ["R218-05"]  # CRC off by one
    # The ID13 CRC rule is one reading of RCN-218 4.2 (U-12): advisory.
    assert all(
        f.advisory for f in check(cut(assign, *_bundle(bytes.fromhex("D0000000005F"))))
    )
    bad_f6 = bytes.fromhex("D4000000 00".replace(" ", ""))
    assert rules(assign, bad_f6.hex() + f"{crc8(list(bad_f6)):02X}") == ["R218-36"]
    bit21 = bytes.fromhex("D000002000")
    assert rules(assign, bit21.hex() + f"{crc8(list(bit21)):02X}") == ["R218-36"]
    res0 = bytes.fromhex("8003000100")
    assert rules(select, res0.hex() + f"{crc8(list(res0)):02X}") == ["R218-21"]
    # res0 sets byte 3 bit 0, stated in 5.1: mandatory.
    assert [
        f.advisory
        for f in check(
            cut(select, *_bundle(bytes.fromhex(res0.hex() + f"{crc8(list(res0)):02X}")))
        )
    ] == [False]
    # Byte 0 bit 6 conflicts with Annex D (U-11): advisory. A ShortInfo
    # whose top bits read 1101 is still a ShortInfo, because the kind
    # follows the command sent, not the reply's bits.
    top1101 = bytes.fromhex("D003000000")
    found = check(
        cut(
            select,
            *_bundle(bytes.fromhex(top1101.hex() + f"{crc8(list(top1101)):02X}")),
        )
    )
    assert [(f.rule, f.advisory) for f in found] == [("R218-21", True)]
    bit6 = bytes.fromhex("C003000000")
    found = check(
        cut(select, *_bundle(bytes.fromhex(bit6.hex() + f"{crc8(list(bit6)):02X}")))
    )
    assert [(f.rule, f.advisory) for f in found] == [("R218-21", True)]
    # A ShortInfo CRC fault is stated in 5.1 and stays mandatory.
    assert [
        f.advisory for f in check(cut(select, *_bundle(bytes.fromhex("800300000000"))))
    ] == [False]
    # ID15 after LOGON_ENABLE carries no CRC and is not checked.
    assert check(cut(bytes.fromhex("FEFF123440"), "2D93", "D8B88DA66336")) == []


def _pom(value: int) -> str:
    """ID 0 with a value, as the two code bytes of channel 2."""
    return bytes([CODE[value >> 6], CODE[value & 0x3F]]).hex().upper()


def benign_script(original: int) -> dict[bytes, list[Cutout]]:
    """A decoder whose CV105 holds `original` and takes every write."""
    v = PARAMS.values()

    def pk(text: str) -> bytes:
        return build_packet(Send(text, 1), v)

    read = pk("$A $BRD 00")
    state = {"value": original}
    script: dict[bytes, list[Cutout]] = {}
    for value in (0x55, original):
        script[pk(f"$A $BWR {value:02X}")] = [
            cut(pk(f"$A $BWR {value:02X}"), "", _pom(value))
        ]
    script[pk("$A $BBIT F0")] = [cut(pk("$A $BBIT F0"), "", _pom(0x54))]
    script[read] = [cut(read, "", _pom(state["value"]))]
    return script


class WritingController(FakeController):
    """FakeController whose read reply follows the last write."""

    def send(self, packet: bytes, repeat: int) -> None:
        v = PARAMS.values()
        read = build_packet(Send("$A $BRD 00", 1), v)
        if len(packet) < 4 or packet[0] != read[0]:
            super().send(packet, repeat)  # not a CV access to the decoder
            return
        if packet[2] == read[2] and packet[1] & 0x0C == 0x0C:
            self.script[read] = [cut(read, "", _pom(packet[3]))]
        if packet[1] & 0x0C == 0x08:  # bit write: bit 0 cleared
            self.script[read] = [cut(read, "", _pom(0x54))]
        super().send(packet, repeat)


def test_pom_value() -> None:
    assert runner.pom_value(bytes.fromhex("A9B4")) == 145
    assert runner.pom_value(bytes.fromhex("59A5D2A9B4")) == 145
    assert runner.pom_value(bytes.fromhex("0FF0")) is None


def test_run_benign_write_and_restore() -> None:
    sc = load(scenario_path("pom-write-benign"))
    ctl = WritingController(benign_script(0x2A), SPEED_ANSWERS)
    results = run_scenario(ctl, sc, PARAMS)
    assert [r.verdict for r in results] == [PASS] * 8
    assert results[1].detail == "confirmed $V = 2A"
    assert results[0].detail == "captured $V = 2A"
    assert ctl.own_sends()[-2][0][-1] == 0x2A  # the original was written back


def test_always_steps_after_a_refused_write() -> None:
    sc = load(scenario_path("pom-write-benign"))
    write = build_packet(Send("$A $BWR 55", 1), PARAMS.values())
    ctl = WritingController(benign_script(0x2A), SPEED_ANSWERS, refuse={write})
    verdicts = [r.verdict for r in run_scenario(ctl, sc, PARAMS)]
    assert verdicts == [PASS, PASS, ERROR, NOT_RUN, NOT_RUN, NOT_RUN, PASS, PASS]


def test_nothing_written_without_the_original() -> None:
    sc = load(scenario_path("pom-write-benign"))
    ctl = FakeController({}, SPEED_ANSWERS)  # never answers the read
    results = run_scenario(ctl, sc, PARAMS)
    assert [r.verdict for r in results] == [FAIL] + [NOT_RUN] * 7  # DYN only
    assert len(ctl.own_sends()) == 1  # only the read went out


def test_sym_not_and_wish_address() -> None:
    assert full("{SYM:0,!00}", "A9B4")  # 145
    assert not full("{SYM:0,!00}", "ACAC")  # 0
    vals = PARAMS.values()
    assert vals["WISH"] == "B8 03"  # format bit, A13..A8 = 0x38, A7..A0 = 3
    wish = compile_pattern("{BITS:0,16," + vals["WISH"] + "}")
    assert wish.fullmatch("".join(_bundle(bytes.fromhex("B80300000000"))))
    # One decoder's ShortInfo, 80 03: long address 3, not short 3.
    assert not wish.fullmatch("56AC8EACACACAAA5")
    assert RunParams(1234, 1, 2, 3).values()["WISH"] == "84 D2"
    assert vals["UIDX"] == "ED CB A9 87" and vals["XRD"] == "E7 FF"
    assert vals["LAT00"] == "04 D2" and vals["LAT01"] == "44 D2"


def _bundled_hex(n: int) -> str:
    """The 16 hex digits of a 48-bit bundled reply."""
    return "".join(_bundle(n.to_bytes(6, "big")))


def test_bits_macro_fields() -> None:
    # A field inside one symbol: bits 42 to 47 are the last symbol.
    low = compile_pattern("{BITS:42,6,3F}")
    assert low.fullmatch(_bundled_hex(0x3F)) and not low.fullmatch(_bundled_hex(0x3E))
    # A field across a symbol boundary: the four bits either side of bit 6.
    mid = compile_pattern("{BITS:4,4,A}")
    assert mid.fullmatch(_bundled_hex(0xA << 40))
    assert mid.fullmatch(_bundled_hex((0xA << 40) | 0xF0000000000F))
    assert not mid.fullmatch(_bundled_hex(0xB << 40))
    # Two fields, and the whole word.
    two = compile_pattern("{BITS:0,16,B8 03;42,1,0}")
    assert two.fullmatch(_bundled_hex(0xB803 << 32))
    assert not two.fullmatch(_bundled_hex((0xB803 << 32) | (1 << 5)))
    whole = compile_pattern("{BITS:0,48,0123456789AB}")
    assert whole.fullmatch(_bundled_hex(0x0123456789AB))
    assert not whole.fullmatch(_bundled_hex(0x0123456789AA))
    for bad in (
        "{BITS:0,16}",  # two parts
        "{BITS:40,16,0000}",  # past bit 47
        "{BITS:0,8,1}",  # one digit for eight bits
        "{BITS:0,4,1F}",  # too many digits
        "{BITS:0,1,2}",  # does not fit in one bit
        "{BITS:0,8,FF;4,8,00}",  # the fields disagree at bits 4 to 7
    ):
        with pytest.raises(MacroError):
            compile_pattern(bad)


def test_bits_macro_is_for_bundled_only(tmp_path: Path) -> None:
    raw = json.loads(scenario_path("dcca-select-shortinfo").read_text())
    raw["name"] = "bits-on-ch1"
    raw["steps"][0]["expect"] = {"ch1": "{BITS:0,4,F}"}
    raw["steps"][0]["id"] = "bits-on-ch1-01"
    for i, st in enumerate(raw["steps"][1:], start=2):
        st["id"] = f"bits-on-ch1-{i:02d}"
    folder = tmp_path / "rcn-218" / "select"
    folder.mkdir(parents=True)
    path = folder / "bits-on-ch1.json"
    path.write_text(json.dumps(raw))
    with pytest.raises(ScenarioError, match="bundled only"):
        load(path)


def test_two_reads_that_differ_stop_the_writes() -> None:
    sc = load(scenario_path("pom-write-benign"))
    read = build_packet(Send("$A $BRD 00", 1), PARAMS.values())

    class Changing(WritingController):
        reads = 0

        def send(self, packet: bytes, repeat: int) -> None:
            if packet == read:
                self.reads += 1
                self.script[read] = [cut(read, "", _pom(0x2A + self.reads))]
            super().send(packet, repeat)

    ctl = Changing(benign_script(0x2A), SPEED_ANSWERS)
    results = run_scenario(ctl, sc, PARAMS)
    assert results[1].verdict == PASS and "differ" in results[1].detail
    assert all(r.verdict == NOT_RUN for r in results[2:6])


def test_features_match_schema_and_website_order() -> None:
    from decoder_railcom.scenario import FEATURES, WEB_FEATURES

    schema = json.loads(
        (Path(__file__).parents[1] / "schema/scenario.schema.json").read_text()
    )
    assert schema["properties"]["feature"]["enum"] == list(FEATURES)
    assert WEB_FEATURES[:5] == ("ch1", "pom", "xpom", "dcca", "search")
    for path in SCENARIOS:
        sc = load(path)
        assert all(st.feature in FEATURES for st in sc.steps), path


def test_summary_and_website_row() -> None:
    def st(feature: str, verdict: str, detail: str = "") -> dict[str, object]:
        return {
            "feature": feature,
            "verdict": verdict,
            "detail": detail,
            "invariants": [],
        }

    steps = [
        st("ch1", PASS),
        st("pom", FAIL),
        st("dcca", NO_REPLY),
        # A pass on a silence check shows nothing about the feature.
        st("dcca", PASS) | {"expects_reply": False},
        st("dcca", NOT_RUN, "no ID15 reply to capture the decoder ID from"),
        st("xpom", NOT_RUN, "$E needs empty_address in the decoder profile"),
    ]
    summary = runner.summarise([{"steps": steps}])
    web = summary["website_row"]
    assert web["ch1"] == "yes" and web["pom"] == "tbd" and web["dcca"] == "no"
    assert web["xpom"] == "tbd" and web["search"] == "tbd"
    assert summary["not_run"] == {"not offered": 1, "profile": 1}


def test_dyn_seen_and_website_row() -> None:
    assert runner.dyn_subindices(bytes.fromhex("59A5D25A99AC")) == [46, 0]
    assert runner.dyn_subindices(bytes.fromhex("A9B459A5D2")) == [46]
    assert runner.dyn_subindices(bytes.fromhex("0F0F0F0F0F0F")) == []
    cut3 = {"packet": "033F95", "ch1": "", "ch2": "5A745C5A99AC"}  # DV 27, DV 0
    other = {"packet": "053F95", "ch1": "", "ch2": "59A5D2"}  # DV 46, not ours
    steps = [
        {
            "feature": "dyn",
            "verdict": DEVIATION,
            "detail": "",
            "invariants": [],
            "cutouts": [cut3, other],
        }
    ]
    summary = runner.summarise([{"steps": steps}], 3)
    assert summary["dyn_seen"] == {"0 real speed": 1, "27 direction state": 1}
    web = summary["website_row"]
    assert web["speed"] == "yes" and web["dir"] == "yes" and web["volts"] == "tbd"


def test_optional_level_gives_absent() -> None:
    from decoder_railcom.runner import ABSENT

    vals = PARAMS.values()
    acks = [cut(SPEED, "A3AC", "0F0F0F0F0F0F")]
    step = _step(None, "{DG}*{DYN:26}{DG}*", "optional")
    assert judge(step, vals, acks, "vehicle").verdict == ABSENT
    steps = [{"feature": "temp", "verdict": ABSENT, "detail": "", "invariants": []}]
    assert runner.summarise([{"steps": steps}])["website_row"]["temp"] == "no"
    for name in ("dyn-variables", "xpom-read", "xf1-location", "xf3-cv-auto"):
        assert {st.level for st in load(scenario_path(name)).steps} == {"optional"}


def test_is_cv_read() -> None:
    from decoder_railcom.dcc import is_cv_read

    assert is_cv_read(bytes.fromhex("03E41000"))  # POM read CV17
    assert is_cv_read(bytes.fromhex("04E4000000"))  # XPOM read, SS = 0
    assert is_cv_read(bytes.fromhex("C4D2E70000"))  # long address 1234
    assert not is_cv_read(bytes.fromhex("03EC6855"))  # POM write
    assert not is_cv_read(bytes.fromhex("033F95"))  # speed
    assert not is_cv_read(bytes.fromhex("FEE4"))  # DCC-A, not a loco


POM_VALUE = "{DG}*{SYM:0,*}{DG}*"


def _read_step(packet: str, window: int, match_all: bool = False) -> Step:
    ch2 = "" if match_all else POM_VALUE
    return Step(
        "s",
        Send(packet, 1),
        None,
        Expect("" if match_all else None, ch2, match_all),
        window,
        (Cite("RCN-217 2025-11-24", "5.1.1", "i"),),
        "mandatory",
        None,
    )


def _send_and_watch(
    ctl: FakeController, step: Step, at: float | None = None
) -> runner.StepResult:
    """One step as run_scenario does it: mark, send, feed, find, watch.
    `at` is when the packet's own cutout was seen, default now."""
    assert step.send is not None
    values = PARAMS.values()
    sent = build_packet(step.send, values)
    stream = runner.Stream(ctl, ctl.mark())
    ctl.send(sent, step.send.repeat)
    stream.feed(sent, step.send.repeat, parse_hex(values["SPD"]), step.cutout_window)
    assert stream.find_sent(sent)
    seen = runner.Sent(sent, time.monotonic() if at is None else at)
    return runner.watch(stream, step, values, address_of(sent), "vehicle", seen)


def _after_own(ctl: FakeController, own: bytes) -> list[bytes]:
    """The packets sent after the last send of `own`."""
    packets = [p for p, _ in ctl.sent]
    last = len(packets) - 1 - packets[::-1].index(own)
    return packets[last + 1 :]


FUNCTIONS = "03 80"  # F0 to F4 off at address 3: no CV access
IDLE = bytes([0xFF, 0x00])


def test_a_window_of_ten_with_one_copy_is_fed_nine_speed_packets() -> None:
    # The decoder acknowledges every packet to it; the step is judged on
    # the whole window (match: all), so all ten cutouts are read.
    ctl = FakeController({}, SPEED_ANSWERS)
    step = _read_step(FUNCTIONS, 10, match_all=True)
    step = replace(step, expect=Expect(None, "{DG}*", True))
    res = _send_and_watch(ctl, step)
    assert res.verdict == PASS and len(res.cutouts) == 10
    # Nine pairs of an idle packet and a speed packet, and nothing more.
    assert _after_own(ctl, bytes.fromhex("0380")) == [IDLE, SPEED] * 9
    assert ctl.fed() == [SPEED] * 9


def test_a_window_no_larger_than_the_copies_is_not_fed() -> None:
    for copies in (2, 3):
        ctl = FakeController({}, SPEED_ANSWERS)
        step = replace(_read_step(FUNCTIONS, 2), send=Send(FUNCTIONS, copies))
        _send_and_watch(ctl, step)
        assert ctl.sent == [(bytes.fromhex("0380"), copies)]


@pytest.mark.parametrize(
    "packet",
    [
        "FE FF 12 34 40",  # DCC-A at address 254
        "81 F9",  # a basic accessory
        "00 00 00",  # broadcast, address 0
        "FF 00",  # the idle packet
    ],
)
def test_a_step_to_an_address_that_is_not_a_vehicle_is_not_fed(packet: str) -> None:
    ctl = FakeController({}, SPEED_ANSWERS)
    step = _read_step(packet, 20)
    _send_and_watch(ctl, step)
    assert ctl.sent == [(parse_hex(packet), 1)]


def test_a_step_to_a_long_address_is_fed_at_that_address() -> None:
    ctl = FakeController({}, SPEED_ANSWERS)
    step = _read_step("C4 D2 80", 5, match_all=True)
    step = replace(step, expect=Expect(None, "", True))
    _send_and_watch(ctl, step)
    assert ctl.fed() == [bytes.fromhex("C4D23F95")] * 4


def test_a_step_without_send_is_fed_only_what_the_buffer_lacks() -> None:
    # A step of window 3 is judged on its first cutout and hands back two;
    # with one fed packet still in flight, a watching step of window 6
    # is owed 6 - 2 - 0 once the cutouts in flight have come in.
    ctl = FakeController({}, SPEED_ANSWERS)
    values = PARAMS.values()
    sent = parse_hex(FUNCTIONS)
    spd = parse_hex(values["SPD"])
    stream = runner.Stream(ctl, ctl.mark())
    ctl.send(sent, 1)
    stream.feed(sent, 1, spd, 3)
    assert stream.find_sent(sent)
    first = replace(_read_step(FUNCTIONS, 3), expect=Expect(None, "{DG}*", False))
    res = runner.watch(stream, first, values, 3, "vehicle", runner.Sent(sent, 0.0))
    assert res.verdict == PASS and len(res.cutouts) == 1
    assert ctl.fed() == [SPEED] * 2
    have = sum(1 for c in stream.buffer if address_of(c.packet) == 3)
    assert have == 2 and stream.feeder.in_flight == 0
    assert stream.feeder.buffered == 2
    watching = replace(first, send=None, cutout_window=6)
    watching = replace(watching, expect=Expect(None, "{DG}*", True))
    res = runner.watch(stream, watching, values, 3, "vehicle", None)
    assert res.verdict == PASS and len(res.cutouts) == 6
    assert ctl.fed() == [SPEED] * 6  # four more, not six


def test_a_vehicle_window_counts_the_fed_speed_packets() -> None:
    ctl = FakeController({}, SPEED_ANSWERS)
    step = replace(_read_step(FUNCTIONS, 8), cutouts_after="vehicle")
    step = replace(step, expect=Expect(None, "{DG}*", True))
    res = _send_and_watch(ctl, step)
    assert res.verdict == PASS and len(res.cutouts) == 8
    assert ctl.fed() == [SPEED] * 7


def test_a_read_that_draws_no_reply_is_fed_in_batches_of_four(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The read's own cutout holds an ACK and nothing more comes: the
    # runner keeps the decoder addressed in batches of four speed
    # packets until 0.5 s after the read's cutout.
    monkeypatch.setattr(runner, "REPLY_TIME_S", 0.5)
    read = bytes.fromhex("03E40700")
    ctl = FakeController({read: [cut(read, "A3AC", "0F")]}, SPEED_ANSWERS)
    started = time.monotonic()
    res = _send_and_watch(ctl, _read_step("03 E4 07 00", 1))
    assert res.verdict == FAIL
    assert time.monotonic() - started >= 0.5
    fed = ctl.fed()
    assert len(fed) >= 8 and len(fed) % 4 == 0 and set(fed) == {SPEED}


def test_a_reply_in_the_sixth_fed_cutout_ends_the_batches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # RCN-217 5.1.1 gives the decoder 0.5 s. The value comes in the
    # cutout of the sixth speed packet fed after the read; the step
    # passes, and no more than three fed packets follow it.
    monkeypatch.setattr(runner, "REPLY_TIME_S", 5.0)
    read = bytes.fromhex("03E40700")
    dyn = cut(SPEED, "A3AC", "5AAC9A5A99AC")
    answers = [dyn] * 5 + [cut(SPEED, "99A5", _pom(145))] + [dyn] * 100
    ctl = FakeController({read: [cut(read, "A3AC", "0F")]}, answers)
    res = _send_and_watch(ctl, _read_step("03 E4 07 00", 1))
    assert res.verdict == PASS and len(res.cutouts) == 7
    assert res.matched is not None and res.matched.ch2 == bytes.fromhex(_pom(145))
    assert 6 <= len(ctl.fed()) <= 9


class OneAtATime(FakeController):
    """A station whose cutout records reach the host one for each
    read, as over a slow link: fed packets can still be in flight when
    a step has its match."""

    def __init__(
        self, script: dict[bytes, list[Cutout]], answers: list[Cutout]
    ) -> None:
        super().__init__(script, answers)
        self.delivered = 0

    def mark(self) -> int:
        return self.delivered

    def cutouts(self, since: int) -> tuple[list[Cutout], int]:
        got = self.stream[since : since + 1]
        self.delivered = max(self.delivered, since + len(got))
        return got, since + len(got)


def test_a_step_ends_with_no_fed_packet_in_flight(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The value comes in the second fed cutout, with two fed packets of
    # the batch still on their way. The step takes their cutouts in
    # before it ends, so a next step that sends the speed packet itself
    # cannot take one of them for its own.
    monkeypatch.setattr(runner, "REPLY_TIME_S", 5.0)
    read = bytes.fromhex("03E40700")
    dyn = cut(SPEED, "A3AC", "5AAC9A5A99AC")
    answers = [dyn, cut(SPEED, "99A5", _pom(145))] + [dyn] * 100
    ctl = OneAtATime({read: [cut(read, "A3AC", "0F")]}, answers)
    res = _send_and_watch(ctl, _read_step("03 E4 07 00", 1))
    assert res.verdict == PASS and len(res.cutouts) == 3
    assert len(ctl.fed()) == 4
    assert ctl.mark() == len(ctl.stream)


def test_a_silence_check_and_a_tentative_step_get_no_batches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(runner, "REPLY_TIME_S", 5.0)
    read = bytes.fromhex("03E40700")
    # match: all is a silence check: its count and no more.
    ctl = FakeController({read: [cut(read)]}, [cut(SPEED)])
    res = _send_and_watch(ctl, _read_step("03 E4 07 00", 3, match_all=True))
    assert res.verdict == PASS and ctl.fed() == [SPEED] * 2
    # A step with an uncertainty records in which cutout the value came
    # (U-05), so its window of two is fed one packet and no batches.
    ctl = FakeController({read: [cut(read, "A3AC", "0F")]}, SPEED_ANSWERS)
    unc = Uncertainty("U-05", "A: in the read's own cutout", None)
    step = replace(_read_step("03 E4 07 00", 2), uncertainty=unc)
    res = _send_and_watch(ctl, step)
    assert res.verdict == FAIL and len(res.cutouts) == 2
    assert ctl.fed() == [SPEED]


def test_the_reply_rule_is_for_cv_access_only(monkeypatch: pytest.MonkeyPatch) -> None:
    # A function packet that draws no POM value is judged on its window.
    monkeypatch.setattr(runner, "REPLY_TIME_S", 5.0)
    ctl = FakeController({}, SPEED_ANSWERS)
    res = _send_and_watch(ctl, _read_step(FUNCTIONS, 3))
    assert res.verdict == FAIL and len(res.cutouts) == 3
    assert ctl.fed() == [SPEED] * 2


def test_a_late_reply_needs_the_next_packet_to_the_address() -> None:
    # The decoder answers a POM read only in the cutout after the next
    # packet to its address (RCN-217 5.1.1 allows it). The station
    # sends only what it is given, and pom-read still passes, because
    # the runner feeds the speed packets the reply rides on.
    class NextPacket(FakeController):
        def send(self, packet: bytes, repeat: int) -> None:
            if packet[0] == 3 and len(packet) == 4 and packet[1] == 0xE4:
                cv = packet[2] + 1
                value = {8: 145, 7: 5, 17: 192, 18: 0, 29: 14}[cv]
                self.script[packet] = [
                    cut(packet, "A3AC", "0F"),
                    cut(SPEED, "99A5", _pom(value)),  # the next packet's
                ]
            super().send(packet, repeat)

    ctl = NextPacket({}, SPEED_ANSWERS)
    results = run_scenario(ctl, load(scenario_path("pom-read")), PARAMS, FACTS)
    assert [r.verdict for r in results] == [PASS] * 5
    # Every value came in the cutout of a fed speed packet.
    for r in results:
        if r.sent is not None and r.sent[1] == 0xE4:
            assert r.matched is not None and r.matched.packet == SPEED
    assert ctl.fed()


class ThreeCopies(WritingController):
    """A decoder that answers a CV read only when it comes as three
    back-to-back copies, as one decoder did (2026-10-30); fewer
    draw ACKs only."""

    def send(self, packet: bytes, repeat: int) -> None:
        read = build_packet(Send("$A $BRD 00", 1), PARAMS.values())
        if packet != read or repeat >= 3:
            super().send(packet, repeat)
            return
        real = self.script[read]
        self.script[read] = [cut(read, "", "0F0F")]
        try:
            super().send(packet, repeat)
        finally:
            self.script[read] = real


def test_retry_answers_read_and_keeps_first_verdict() -> None:
    sc = load(scenario_path("pom-write-benign"))
    read = build_packet(Send("$A $BRD 00", 1), PARAMS.values())
    ctl = ThreeCopies(benign_script(0x2A), SPEED_ANSWERS)
    results = run_scenario(ctl, sc, PARAMS, retry=config.Retry())
    # Every read fails on the scenario's single send and passes on the
    # retry; the writes need no retry and so the scenario completes.
    expected = [FAIL, FAIL, PASS, FAIL, PASS, FAIL, PASS, FAIL]
    assert [r.verdict for r in results] == expected
    assert results[0].detail == "captured $V = 2A (retry 1)"
    assert [(r.retry, r.repeat, r.verdict) for r in results[0].retries] == [
        (1, 3, PASS)
    ]
    assert not results[2].retries  # a write is never retried
    assert (read, 3) in ctl.sent
    assert ctl.own_sends()[-3][0][-1] == 0x2A  # the original written, read, retried

    steps = [runner.step_json(r) for r in results]
    summary = runner.summarise([{"name": sc.name, "steps": steps}])
    assert len(summary["retried"]) == 5
    assert summary["retried"][0]["answered_on_retry"] == 1
    assert summary["website_row"]["pom"] == "yes"
    lines = [
        json.loads(v)
        for v in vector_lines({"date": "d", "decoder": {}}, sc.name, results)
    ]
    retry_lines = [v for v in lines if v["retry"] == 1]
    assert retry_lines and all(v["repeat"] == 3 for v in retry_lines)
    assert any(v["matched"] for v in retry_lines)


def test_retry_off_and_limit() -> None:
    sc = load(scenario_path("pom-write-benign"))
    ctl = FakeController({}, SPEED_ANSWERS)  # never answers the read
    results = run_scenario(ctl, sc, PARAMS, retry=config.Retry(max_retries=2))
    assert [r.verdict for r in results[0].retries] == [FAIL, FAIL]
    assert len(ctl.own_sends()) == 3  # the read and two retries, nothing written
    ctl = FakeController({}, SPEED_ANSWERS)
    results = run_scenario(ctl, sc, PARAMS, retry=config.Retry(max_retries=0))
    assert not results[0].retries and len(ctl.own_sends()) == 1


def test_config_retry(tmp_path: Path) -> None:
    path = tmp_path / "decoder-railcom.toml"
    path.write_text("[retry]\nmax_retries = 2\nrepeat = 4\n")
    assert config.load(path, None).retry == config.Retry(2, 4)
    assert config.load(None, None).retry == config.Retry(1, 3)
    path.write_text("[retry]\nrepeat = 0\n")
    with pytest.raises(config.ConfigError, match="repeat"):
        config.load(path, None)


class StubbornRestore(WritingController):
    """A decoder that takes the write of the original value back only
    when it comes as `needs` copies; fewer draw ACKs only and change
    nothing, as one decoder did with two copies (2026-10-30)."""

    needs = 3

    def send(self, packet: bytes, repeat: int) -> None:
        restore = build_packet(Send("$A $BWR 2A", 1), PARAMS.values())
        if packet != restore or repeat >= self.needs:
            super().send(packet, repeat)
            return
        real = self.script[restore]
        self.script[restore] = [cut(restore, "", "0F0F")]
        try:
            FakeController.send(self, packet, repeat)  # nothing written
        finally:
            self.script[restore] = real


def test_cv_write_packets() -> None:
    from decoder_railcom.dcc import is_cv_write

    assert is_cv_write(bytes.fromhex("03EC6855"))  # POM byte write
    assert is_cv_write(bytes.fromhex("03E868F0"))  # POM bit write
    assert not is_cv_write(bytes.fromhex("03E46800"))  # read
    assert not is_cv_write(bytes.fromhex("03F500FF"))  # short form


def test_restore_write_retried() -> None:
    sc = load(scenario_path("pom-write-benign"))
    ctl = StubbornRestore(benign_script(0x2A), SPEED_ANSWERS)
    results = run_scenario(ctl, sc, PARAMS, retry=config.Retry())
    restore, readback = results[6], results[7]
    assert restore.verdict == FAIL  # the scenario's own two copies
    assert [(r.repeat, r.verdict) for r in restore.retries] == [(3, PASS)]
    assert readback.verdict == PASS
    assert not any(runner.unconfirmed_restore(r) for r in results)
    assert not results[2].retries  # a write that is not a restore: never


def test_restore_never_confirmed_is_reported() -> None:
    sc = load(scenario_path("pom-write-benign"))
    ctl = StubbornRestore(benign_script(0x2A), SPEED_ANSWERS)
    ctl.needs = 99
    results = run_scenario(ctl, sc, PARAMS, retry=config.Retry())
    assert [runner.unconfirmed_restore(r) for r in results[6:]] == [True, True]
    steps = [runner.step_json(r) for r in results]
    summary = runner.summarise([{"name": sc.name, "steps": steps}])
    assert [r["step"] for r in summary["restore_unconfirmed"]] == [
        results[6].step.name,
        results[7].step.name,
    ]


def test_power_cut_before_send(tmp_path: Path) -> None:
    sent = bytes.fromhex("00DD02")
    reply = cut(sent, ch2="A3AC99A536AC")
    ctl = FakeController({sent: [reply]})
    sc = load(scenario_path("track-search"))
    results = run_scenario(ctl, sc, PARAMS)
    # The cut comes before the speed packets that wake the decoder, then
    # the three XF2 bursts follow without another cut.
    assert ctl.power_cuts == [1.5]
    wake = SPEED
    assert ctl.own_sends() == [(wake, 1)] + [(sent, 15)] * 3
    assert ctl.fed() == [wake] * 9
    assert {r.verdict for r in results} == {"PASS"}

    step = {
        "name": "s",
        "power_cut_ms": 100,
        "expect": {"ch2": ""},
        "cutout_window": 1,
        "cites": [{"document": "RCN-217 2025-11-24", "clause": "5.2.3", "item": "i"}],
        "level": "mandatory",
    }
    first = {**step, "send": {"packet": "$A $SPD"}}
    del first["power_cut_ms"]
    with pytest.raises(ScenarioError, match="power_cut_ms needs a send"):
        load(_write_scenario(tmp_path / "t-cut.json", [first, step]))


# -- the no-CV-write batch of 2026-10-30 on two scripted decoders --


class SimpleDecoder(FakeController):
    """A decoder at short address 3 that acknowledges every packet to
    it with an ACK, alternates ADR1 and ADR2 in channel 1, answers a
    POM read of CV8 with 145, and nothing else: no XPOM, no CV-Auto,
    no DCC-A."""

    toggle = 0

    def send(self, packet: bytes, repeat: int) -> None:
        if packet[0] == 3 and packet not in self.script:
            ch2 = _pom(145) if packet[1:3] == b"\xe4\x07" else "0F"
            cutouts = []
            for _ in range(repeat):
                ch1 = ("A3AC", "99A5")[self.toggle]
                self.toggle ^= 1
                cutouts.append(cut(packet, ch1, ch2))
            self.script[packet] = cutouts
            super().send(packet, 1)
            return
        super().send(packet, repeat)


@pytest.mark.parametrize(
    ("name", "verdicts"),
    [
        ("instruction-coverage", [PASS] * 9),
        ("reserved-instructions", [PASS] * 6),
        ("reserved-cv-forms", [PASS] * 4),
        ("silence-other-addresses", [PASS] * 7),
        ("xpom-block", [PASS, PASS, ABSENT, ABSENT]),
        ("capability-page", [ABSENT] * 3),
        ("data-spaces-cv", [ABSENT] * 3),
        ("cv-auto-stream", [PASS, runner.ABSENT, PASS]),
        ("broadcast-other-silent", [PASS] * 7),
        ("reply-soak", [PASS]),
        # Reads of CVs the simple decoder lacks are optional: ABSENT.
        ("cv-identity-read", [ABSENT, ABSENT]),
        ("xpom-queue", [ABSENT] * 4),
    ],
)
def test_batch_on_a_simple_decoder(name: str, verdicts: list[str]) -> None:
    sc = load(scenario_path(name))
    ctl = SimpleDecoder({}, SPEED_ANSWERS)
    results = run_scenario(ctl, sc, PARAMS, FACTS)
    assert [r.verdict for r in results] == verdicts, [r.detail for r in results]
    assert all(not r.findings for r in results)


def _id13(flags: int, count: int) -> tuple[str, str]:
    body = bytes([0xD0 | (flags >> 4), ((flags & 0xF) << 4) | (count >> 8)])
    body += bytes([count & 0xFF, 0, 0])
    return _bundle(body + bytes([crc8(list(body))]))


class DccaDecoder(SimpleDecoder):
    """A DCC-A decoder: ID15 to every LOGON_ENABLE, ShortInfo to Read
    ShortInfo, ID13 to a clear and to an assign of a vehicle address,
    eight NACKs to an assign of anything else and to a WriteBlock,
    and then answers at the assigned address."""

    assigned = 3
    long_form = False
    count = 0x123  # the changecount ID13 reports
    zid = b""
    cleared_at: bytes | None = None
    nacks = ("3C3C", "3C" * 6)

    def _reply(self, packet: bytes) -> tuple[str, str] | None:
        if packet[1] == 0xFF:  # LOGON_ENABLE NOW
            self.zid = packet[2:4]
            return ("2D93", "D8B88DA66336")
        if packet[1] >> 4 == 0xD:  # SELECT
            sub = packet[7]
            if sub == 0xFF:
                return ("56AC", "8EACACACAAA5")
            if sub == 0xFB:
                self.cleared_at = self.zid
                return _id13(0, 0x123)
            if sub == 0xFC:
                return self.nacks
            return None
        if packet[1] >> 4 == 0xE:  # LOGON_ASSIGN
            hi, lo = packet[7] & 0x3F, packet[8]
            if hi == 0x38:
                self.assigned, self.long_form = lo, False
            elif hi <= 0x27:
                self.assigned, self.long_form = (hi << 8) | lo, True
            else:
                return self.nacks
            foreign = self.cleared_at is not None and self.cleared_at != self.zid
            return _id13(0x01 if foreign else 0, self.count)
        return None

    def send(self, packet: bytes, repeat: int) -> None:
        if packet[0] == 0xFE:
            reply = self._reply(packet)
            self.script[packet] = [cut(packet, *reply)] if reply else [cut(packet)]
            super(SimpleDecoder, self).send(packet, repeat)
            return
        if address_of(packet) == self.assigned and packet[0] != 3:
            a = self.assigned
            adr1, adr2 = (0x80 | (a >> 8), a & 0xFF) if self.long_form else (0, a)
            i = 2 if packet[0] >= 192 else 1
            ch2 = _pom(145) if packet[i : i + 2] == b"\xe4\x07" else "0F"
            halves = (
                f"{CODE[4 | (adr1 >> 6)]:02X}{CODE[adr1 & 0x3F]:02X}",
                f"{CODE[8 | (adr2 >> 6)]:02X}{CODE[adr2 & 0x3F]:02X}",
            )
            cutouts = []
            for _ in range(repeat):
                cutouts.append(cut(packet, halves[self.toggle], ch2))
                self.toggle ^= 1
            self.script[packet] = cutouts
            super(SimpleDecoder, self).send(packet, 1)
            return
        if packet[0] == 3 and self.assigned != 3:
            self.script[packet] = [cut(packet, "A3AC", "")]  # not addressed now
            super(SimpleDecoder, self).send(packet, repeat)
            return
        super().send(packet, repeat)


@pytest.mark.parametrize(
    ("name", "verdicts"),
    [
        ("dcca-assign-boundaries", [PASS] * 18),
        ("dcca-changeflags", [PASS] * 5),
        ("dcca-station-flag", [PASS] * 5),
        ("dcca-sequence-rules", [PASS] * 9),
        ("dcca-writeblock-readonly", [PASS] * 3),
    ],
)
def test_batch_on_a_dcca_decoder(name: str, verdicts: list[str]) -> None:
    sc = load(scenario_path(name))
    ctl = DccaDecoder({}, SPEED_ANSWERS)
    results = run_scenario(ctl, sc, RunParams(3, 0x1234, 0x4321, 0x40), FACTS)
    assert [r.verdict for r in results] == verdicts, [
        (r.step.name, r.verdict, r.detail) for r in results
    ]


def test_station_flag_deviates_when_f0_stays_clear() -> None:
    class NoF0(DccaDecoder):
        def _reply(self, packet: bytes) -> tuple[str, str] | None:
            self.cleared_at = None
            return super()._reply(packet)

    sc = load(scenario_path("dcca-station-flag"))
    results = run_scenario(
        NoF0({}, SPEED_ANSWERS), sc, RunParams(3, 0x1234, 0x4321, 0x40)
    )
    assert [r.verdict for r in results] == [PASS, PASS, PASS, PASS, DEVIATION]


def _dg36(ident: int, data: bytes) -> str:
    """A 36-bit channel 2 datagram: the ID and four data bytes as six codes."""
    n = (ident << 32) | int.from_bytes(data, "big")
    return bytes(CODE[(n >> (30 - 6 * k)) & 0x3F] for k in range(6)).hex().upper()


class CvDecoder(DccaDecoder):
    """A model decoder behind the fake with a CV store: POM, XPOM and the
    short form with the two-copy rule, the CV31/CV32 window on CVs 257
    to 512, the read-only RailCom block and capability page, and a
    DCC-A changecount that rises on every CV change. `copies` is the
    number of copies a write needs; `xpom` False ignores XPOM."""

    copies = 2
    xpom = True
    CAPABILITY: ClassVar[dict[int, int]] = {0: 1, 16: 2, 17: 1, 33: 0x0E}
    BLOCK: ClassVar[dict[int, int]] = {0: 145, 1: 0, 128: 2, 129: 1}

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.cv: dict[int, int] = {1: 3, 8: 145, 31: 0, 32: 0, 105: 0x2A}

    def _slot(self, p31: int, p32: int, off: int) -> tuple[str, int]:
        if p31 == 0 and p32 <= 3:
            return "cv", p32 * 256 + off + 1
        return {(0, 254): "cap", (0, 255): "blk"}.get((p31, p32), "none"), off

    def _where(self, n: int) -> tuple[str, int]:
        if n < 257:
            return "cv", n
        return self._slot(self.cv[31], self.cv[32], n - 257)

    def _get(self, where: tuple[str, int]) -> int | None:
        kind, i = where
        if kind == "cv":
            return self.cv.get(i)
        if kind == "cap":
            return self.CAPABILITY.get(i, 0)
        if kind == "blk":
            return self.BLOCK.get(i, 0)
        return None

    def _set(self, where: tuple[str, int], value: int) -> None:
        kind, i = where
        if kind == "cv" and self.cv.get(i) != value:
            self.cv[i] = value
            self.count = (self.count + 1) & 0xFFF

    def _pom_reply(self, where: tuple[str, int]) -> str:
        v = self._get(where)
        return "0F3C" if v is None else _pom(v)

    def _cv_reply(self, p: bytes, repeat: int) -> str | None:
        """Channel 2 for a CV access at the short address, or None."""
        kind = p[1] >> 4
        if kind == 0xF and p[1] & 0xF == 5 and len(p) == 4:  # CV31/32 short form
            if repeat >= self.copies:
                self._set(("cv", 31), p[2])
                self._set(("cv", 32), p[3])
            return _pom(self.cv[31]) + _pom(self.cv[32])
        if kind != 0xE:
            return None
        kk = (p[1] >> 2) & 3
        if len(p) == 4:  # POM long form
            where = self._where(((p[1] & 3) << 8 | p[2]) + 1)
            data, ident = p[3], None
        elif self.xpom and len(p) >= 5:  # XPOM
            where = self._slot(p[2], p[3], p[4])
            data, ident = (p[5] if len(p) > 5 else 0), 8 + (p[1] & 3)
        else:
            return "0F"
        if kk == 3 and repeat >= self.copies:  # byte write
            self._set(where, data)
        elif kk == 2 and repeat >= self.copies:  # bit write 1111-DBBB
            old = self._get(where)
            if old is not None:
                bit, val = 1 << (data & 7), (data >> 3) & 1
                self._set(where, (old | bit) if val else (old & ~bit))
        if ident is None:
            return self._pom_reply(where)
        kind_, i = where
        vals = bytes((self._get((kind_, i + k)) or 0) for k in range(4))
        return _dg36(ident, vals)

    def send(self, packet: bytes, repeat: int) -> None:
        if packet[0] == 3 and self.assigned == 3:
            reply = self._cv_reply(packet, repeat)
            if reply is not None:
                ch1 = ("A3AC", "99A5")[self.toggle]
                self.toggle ^= 1
                self.script[packet] = [cut(packet, ch1, reply)]
                # Every copy has its own cutout on the track.
                FakeController.send(self, packet, repeat)
                return
        super().send(packet, repeat)


# The model's pointer starts at 0, 0. A restore of CV31 or CV32 is
# NOT_RUN where the second of the two reads before it finds the
# original value still there. The first read is not judged; the second
# is ABSENT where the scenario left the CV changed, and the restore is
# then sent. Lists are in file order.
C2_VERDICTS = {
    "pom-write-single-copy": [PASS] * 6,
    "pom-write-interrupted": [PASS] * 8,
    # The single copy is not taken, so neither CV was changed.
    "pom-short-form-single-copy": [PASS] * 9 + [NOT_RUN, PASS, PASS, NOT_RUN],
    "xpom-write-benign": [PASS] * 11,
    "pom-readonly-write": [PASS] * 14 + [NOT_RUN, PASS, ABSENT, PASS],
    "dcca-changecount": [PASS] * 9,
    "paging-window": [PASS] * 12 + [NOT_RUN, PASS, PASS, NOT_RUN],
    "capability-page-pom": [PASS] * 16 + [NOT_RUN, PASS, ABSENT, PASS],
    "pom-railcom-block": [PASS] * 16 + [NOT_RUN, PASS, ABSENT, PASS],
}


@pytest.mark.parametrize("name", sorted(C2_VERDICTS))
def test_benign_writes_on_a_model_decoder(name: str) -> None:
    sc = load(scenario_path(name))
    ctl = CvDecoder({}, SPEED_ANSWERS)
    params = RunParams(3, 0x1234, 0x4321, 0x40, benign_cv=105)
    results = run_scenario(ctl, sc, params, FACTS)
    assert [r.verdict for r in results] == C2_VERDICTS[name], [
        (r.step.name, r.verdict, r.detail) for r in results
    ]
    assert ctl.cv == {1: 3, 8: 145, 31: 0, 32: 0, 105: 0x2A}  # all restored


class IdentityCvDecoder(CvDecoder):
    """A model decoder with the identity and configuration CVs set, for
    the read-only scenarios that capture them."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.cv.update({7: 5, 12: 1, 17: 192, 18: 0, 28: 131, 29: 12})


@pytest.mark.parametrize(
    ("name", "verdicts"),
    [
        ("pom-read-back-to-back", [PASS] * 10),
        ("cv-identity-read", [PASS, PASS]),
        # The model sends no ID 3: the optional step is ABSENT.
        ("ch1-id3-info", [PASS, PASS, ABSENT]),
        ("xpom-queue", [PASS] * 4),
    ],
)
def test_reads_on_a_model_decoder(name: str, verdicts: list[str]) -> None:
    sc = load(scenario_path(name))
    ctl = IdentityCvDecoder({}, SPEED_ANSWERS)
    params = RunParams(3, 0x1234, 0x4321, 0x40, benign_cv=105)
    results = run_scenario(ctl, sc, params, FACTS)
    assert [r.verdict for r in results] == verdicts, [
        (r.step.name, r.verdict, r.detail) for r in results
    ]
    assert all(not r.findings for r in results)


class AddressModelDecoder(IdentityCvDecoder):
    """The identity model plus two address behaviours: CV access is
    answered at the assigned long address from the same CV store, and
    with CV28 bit 2 set channel 1 falls silent after eight packets to
    the decoder's own address until the next LOGON_ASSIGN."""

    own = 0  # own packets since the last assign, counted while dynamic

    def _long_halves(self) -> tuple[str, str]:
        a = self.assigned
        adr1, adr2 = 0x80 | (a >> 8), a & 0xFF
        return (
            f"{CODE[4 | (adr1 >> 6)]:02X}{CODE[adr1 & 0x3F]:02X}",
            f"{CODE[8 | (adr2 >> 6)]:02X}{CODE[adr2 & 0x3F]:02X}",
        )

    def send(self, packet: bytes, repeat: int) -> None:
        if packet[0] == 0xFE and packet[1] >> 4 == 0xE:  # LOGON_ASSIGN
            self.own = 0
        start = len(self.stream)
        long_cv = (
            self.long_form
            and packet[0] >= 192
            and address_of(packet) == self.assigned
            and self._cv_reply(b"\x03" + packet[2:], repeat)
        )
        if long_cv:
            halves = self._long_halves()
            self.script[packet] = [cut(packet, halves[self.toggle], long_cv)]
            self.toggle ^= 1
            FakeController.send(self, packet, 1)
        else:
            super().send(packet, repeat)
        # Dynamic channel 1: strip the address from own cutouts past
        # the eighth since the last assign.
        if self.cv.get(28, 0) & 4 and address_of(packet) == self.assigned:
            for i in range(start, len(self.stream)):
                c = self.stream[i]
                if c.packet == packet:
                    self.own += 1
                    if self.own > 8:
                        self.stream[i] = Cutout(c.packet, b"", c.ch2, False)


@pytest.mark.parametrize(
    ("name", "verdicts"),
    [
        ("dcca-assign-temporary-cvs", [PASS] * 20),
        ("ch1-dynamic-resume", [PASS] * 12),
    ],
)
def test_address_scenarios_on_a_model_decoder(name: str, verdicts: list[str]) -> None:
    sc = load(scenario_path(name))
    ctl = AddressModelDecoder({}, SPEED_ANSWERS)
    params = RunParams(3, 0x1234, 0x4321, 0x40, long_address=1234, benign_cv=105)
    results = run_scenario(ctl, sc, params, FACTS)
    assert [r.verdict for r in results] == verdicts, [
        (r.step.name, r.verdict, r.detail) for r in results
    ]
    assert all(not r.findings for r in results)
    assert ctl.cv[28] == 131 and ctl.assigned == 3  # restored and assigned back


def test_dynamic_channel_1_that_never_stops_is_caught() -> None:
    class StaysOn(AddressModelDecoder):
        own = -1000  # never reaches eight

    sc = load(scenario_path("ch1-dynamic-resume"))
    params = RunParams(3, 0x1234, 0x4321, 0x40, long_address=1234, benign_cv=105)
    results = run_scenario(StaysOn({}, SPEED_ANSWERS), sc, params)
    verdicts = [r.verdict for r in results]
    assert verdicts[5] == FAIL and verdicts[10:] == [PASS, PASS]  # still restored


def test_single_copy_writes_are_caught() -> None:
    class OneCopy(CvDecoder):
        copies = 1

    params = RunParams(3, 0x1234, 0x4321, 0x40, benign_cv=105)
    expected = {
        "pom-write-single-copy": [PASS, PASS, DEVIATION, FAIL, PASS, PASS],
        "pom-write-interrupted": [
            PASS,
            PASS,
            DEVIATION,
            PASS,
            DEVIATION,
            FAIL,
            PASS,
            PASS,
        ],
        # CV31 was 0 already, so its read-back still passes: the vacuity
        # the scenario's notes warn of. For the same reason the CV31
        # restore is not sent; CV32 was changed and is written back.
        "pom-short-form-single-copy": [PASS] * 4
        + [DEVIATION, PASS, FAIL, PASS, PASS, NOT_RUN, PASS, ABSENT, PASS],
        "xpom-write-benign": [PASS] * 6 + [DEVIATION, FAIL, PASS, PASS, PASS],
    }
    for name, verdicts in expected.items():
        sc = load(scenario_path(name))
        results = run_scenario(OneCopy({}, SPEED_ANSWERS), sc, params, FACTS)
        assert [r.verdict for r in results] == verdicts, name


def test_xpom_write_scenario_without_xpom() -> None:
    class NoXpom(CvDecoder):
        xpom = False

    sc = load(scenario_path("xpom-write-benign"))
    ctl = NoXpom({}, SPEED_ANSWERS)
    params = RunParams(3, 0x1234, 0x4321, 0x40, benign_cv=105)
    results = run_scenario(ctl, sc, params, FACTS)
    assert [r.verdict for r in results] == [PASS, PASS] + [ABSENT] * 4 + [
        PASS,
        PASS,
        ABSENT,
        PASS,
        PASS,
    ]
    assert ctl.cv[105] == 0x2A


def test_changecount_that_does_not_move_deviates() -> None:
    class Frozen(CvDecoder):
        def _set(self, where: tuple[str, int], value: int) -> None:
            kind, i = where
            if kind == "cv":
                self.cv[i] = value  # no count

    sc = load(scenario_path("dcca-changecount"))
    results = run_scenario(
        Frozen({}, SPEED_ANSWERS), sc, RunParams(3, 0x1234, 0x4321, 0x40, benign_cv=105)
    )
    assert [r.verdict for r in results] == [PASS] * 5 + [
        DEVIATION,
        PASS,
        DEVIATION,
        PASS,
    ]
    assert not runner.summarise([{"steps": [runner.step_json(r) for r in results]}])[
        "restore_unconfirmed"
    ]


def test_needs_makes_a_step_not_run(tmp_path: Path) -> None:
    cite = [{"document": "RCN-217 2025-11-24", "clause": "5.7", "item": "i"}]
    steps: list[dict[str, object]] = [
        {
            "name": "on",
            "send": {"packet": "$A DD 83", "repeat": 1},
            "expect": {"ch2": "{DG}+"},
            "cutout_window": 1,
            "cites": cite,
            "level": "optional",
        },
        {
            "name": "stream",
            "expect": {"ch2": "{DG}*{SYM:12,*}{CODE}{4}{DG}*"},
            "cutout_window": 2,
            "cites": cite,
            "level": "optional",
        },
        {
            "name": "after",
            "needs": "stream",
            "expect": {"ch2": "(?:(?!{SYM:12,*}){DG})*", "match": "all"},
            "cutout_window": 2,
            "cites": cite,
            "level": "advisory",
        },
    ]
    sc = load(_write_scenario(tmp_path / "n.json", steps))
    results = run_scenario(SimpleDecoder({}, SPEED_ANSWERS), sc, PARAMS)
    assert [r.verdict for r in results] == [PASS, ABSENT, NOT_RUN]
    assert results[2].detail == "needs 'stream', which was ABSENT"
    summary = runner.summarise([{"steps": [runner.step_json(r) for r in results]}])
    assert summary["not_run"] == {"needs": 1}
    steps[2]["needs"] = "later"
    with pytest.raises(ScenarioError, match="not an earlier step"):
        load(_write_scenario(tmp_path / "n.json", steps))


def test_uncertainty_step_cannot_be_mandatory(tmp_path: Path) -> None:
    step = {
        "name": "s",
        "send": {"packet": "FE FF $ZID $S", "repeat": 1},
        "expect": {"ch1": "{SYM:15,*}", "ch2": "{CODE}{6}"},
        "cutout_window": 1,
        "cites": [{"document": "RCN-218 2026-07-27", "clause": "3.2", "item": "i"}],
        "level": "mandatory",
        "uncertainty": {"id": "U-06", "pass": "B: logs on"},
    }
    with pytest.raises(ScenarioError, match="cannot be mandatory"):
        load(_write_scenario(tmp_path / "u.json", [step], status="tentative"))
    step["level"] = "optional"
    sc = load(_write_scenario(tmp_path / "u.json", [step], status="tentative"))
    assert sc.steps[0].uncertainty is not None
    assert sc.steps[0].uncertainty.id == "U-06"
    assert sc.steps[0].uncertainty.misses is None
    assert sc.layer == "tentative" and sc.depth == "light"
    # An uncertainty step needs the tentative status, and a tentative
    # scenario needs an uncertainty step.
    with pytest.raises(ScenarioError, match="status must be tentative"):
        load(_write_scenario(tmp_path / "u.json", [step]))
    del step["uncertainty"]
    with pytest.raises(ScenarioError, match="needs an uncertainty step"):
        load(_write_scenario(tmp_path / "u.json", [step], status="tentative"))
    # A file outside the area folders does not load.
    with pytest.raises(ScenarioError, match="must be in an area folder"):
        load(_write_scenario(tmp_path / "u.json", [step], "rcn-217/dcca"))


def test_summary_readings() -> None:
    u = {"id": "U-20", "passes": "B: logs on", "misses": "A: silent"}
    steps = [
        {
            "name": "wrap",
            "feature": "dcca",
            "verdict": ABSENT,
            "detail": "",
            "uncertainty": u,
        },
        {
            "name": "fall",
            "feature": "dcca",
            "verdict": PASS,
            "detail": "",
            "uncertainty": u,
        },
        {
            "name": "skip",
            "feature": "dcca",
            "verdict": NOT_RUN,
            "detail": "x",
            "uncertainty": u,
        },
        {
            "name": "plain",
            "feature": "dcca",
            "verdict": PASS,
            "detail": "",
            "uncertainty": None,
        },
    ]
    summary = runner.summarise([{"name": "t", "steps": steps}])
    seen = summary["readings"]["U-20"]
    assert [r["consistent_with"] for r in seen] == ["A: silent", "B: logs on"]
    assert [r["step"] for r in seen] == ["wrap", "fall"]
    assert "U-20" in runner.summarise([{"steps": steps}])["readings"]


TENTATIVE = {
    "pom-id0-late": SimpleDecoder,
    "pom-on-id12": SimpleDecoder,
    "missing-cv": SimpleDecoder,
    "xf3-encoding": SimpleDecoder,
    "cvauto-id": SimpleDecoder,
    "dcca-ack-code": DccaDecoder,
    "select-reserved": DccaDecoder,
    "session-wrap": DccaDecoder,
    "stored-session": DccaDecoder,
    "dcca-clear-before-assign": DccaDecoder,
    "dcca-assign-reserved": DccaDecoder,
    "cvauto-after-off": SimpleDecoder,
    "dcca-changecount": CvDecoder,
    "paging-window": CvDecoder,
}


@pytest.mark.parametrize("name", sorted(TENTATIVE))
def test_tentative_scenarios_never_fail(name: str) -> None:
    """A tentative scenario records readings; on any decoder it has no
    FAIL and no ERROR, and the results carry the U ids."""
    sc = load(scenario_path(name))
    ctl = TENTATIVE[name]({}, SPEED_ANSWERS)
    params = RunParams(3, 0x1234, 0x4321, 0x40, benign_cv=105, missing_cv=1024)
    results = run_scenario(ctl, sc, params)
    assert not {r.verdict for r in results} & {FAIL, ERROR}, [
        (r.step.name, r.verdict, r.detail) for r in results
    ]
    steps = [runner.step_json(r) for r in results]
    ids = {s["uncertainty"]["id"] for s in steps if s["uncertainty"]}
    assert len(ids) == 1
    summary = runner.summarise([{"name": sc.name, "steps": steps}])
    assert set(summary["readings"]) <= ids
    lines = vector_lines({"date": "d", "decoder": {}}, sc.name, results)
    tagged = [json.loads(ln) for ln in lines if "uncertainty" in ln]
    assert all(v["uncertainty"] in ids for v in tagged)


def test_readings_on_a_simple_decoder() -> None:
    """The fake answers a POM read in the first cutout: reading A of
    U-05, and nothing for reading B."""
    sc = load(scenario_path("pom-id0-late"))
    results = run_scenario(SimpleDecoder({}, SPEED_ANSWERS), sc, PARAMS)
    assert [r.verdict for r in results] == [PASS, ABSENT, ABSENT]
    steps = [runner.step_json(r) for r in results]
    seen = runner.summarise([{"name": sc.name, "steps": steps}])["readings"]["U-05"]
    assert [r["consistent_with"] for r in seen] == [
        "A: the value comes in the cutout after the POM packet itself",
        None,
    ]


def test_layers_nest_and_triage_covers_the_features() -> None:
    from decoder_railcom.scenario import AREAS, LAYERS

    loaded = [load(p) for p in SCENARIOS]
    by_layer = {layer: [sc for sc in loaded if sc.layer == layer] for layer in LAYERS}
    assert {k: len(v) for k, v in by_layer.items()} == {
        "triage": 25,
        "light": 35,
        "full": 5,
        "tentative": 14,
    }
    # The tentative layer holds every scenario with status tentative,
    # and only those; the default run stops below it.
    assert all(sc.status == "tentative" for sc in by_layer["tentative"])
    assert all(sc.status == "firm" for sc in by_layer["full"])
    assert not any(sc.in_layer("full") for sc in by_layer["tentative"])
    # Every scenario is under the standard whose requirement it tests:
    # it cites that standard somewhere. A scenario that cites only the
    # packet standards (RCN-211 to RCN-214), which have no folder, is
    # under rcn-217, since the reply it checks is a RailCom reply.
    for sc in loaded:
        cited = {c.document.split()[0].lower() for st in sc.steps for c in st.cites}
        if cited & set(AREAS):
            assert sc.standard in cited, (sc.name, sc.standard, cited)
        else:
            assert sc.standard == "rcn-217", (sc.name, cited)
    triage = by_layer["triage"]
    # Triage writes no CV.
    from decoder_railcom.dcc import is_cv_write

    values = PARAMS.values() | {"M": "00"}
    for sc in triage:
        for st in sc.steps:
            if st.send is not None:
                assert not is_cv_write(build_packet(st.send, values)), (
                    sc.name,
                    st.name,
                )
    # Every feature any scenario tests has a triage scenario, bar the
    # live values that only dyn-variables-lite watches optionally.
    tested = {st.feature for sc in loaded for st in sc.steps}
    in_triage = {st.feature for sc in triage for st in sc.steps}
    assert tested <= in_triage, tested - in_triage
    assert sum(len(sc.steps) for sc in triage) < 100
    sc = load(scenario_path("dyn-variables-lite"))
    assert sc.in_layer("triage") and sc.in_layer("full")
    full = load(scenario_path("dyn-variables"))
    assert not full.in_layer("light") and full.in_layer("full")
    assert {st.cutout_window for st in sc.steps} == {1000}


def test_layer_option_filters_and_marks_the_row(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # A check covers every file, whatever the layer; a folder means
    # every file under it.
    assert runner.main(["--check", "--layer", "triage", str(SCENARIO_DIR)]) == 0
    out = capsys.readouterr().out
    assert "left out" not in out
    assert out.count("\nok  ") + out.startswith("ok  ") == 79
    steps = [{"feature": "volts", "verdict": ABSENT, "detail": "", "invariants": []}]
    assert runner.summarise([{"steps": steps}])["website_row"]["volts"] == "no"
    lite = runner.summarise([{"steps": steps}], layer="triage")
    assert lite["website_row"]["volts"] == "tbd" and lite["layer"] == "triage"
    runner.print_summary(lite)
    assert "a triage run" in capsys.readouterr().out


def test_website_row_only_on_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A summary without the row prints no row; --summary prints it only
    with --website-row, recomputed from the recorded steps."""
    steps = [
        {
            "name": "s",
            "feature": "ch1",
            "verdict": PASS,
            "detail": "",
            "invariants": [],
            "cutouts": [],
        }
    ]
    summary = runner.summarise([{"steps": steps}])
    del summary["website_row"]
    runner.print_summary(summary)
    assert "website row" not in capsys.readouterr().out

    results = tmp_path / "results.json"
    results.write_text(
        json.dumps(
            {"parameters": {"address": 3}, "scenarios": [{"name": "x", "steps": steps}]}
        )
    )
    monkeypatch.chdir(SCENARIO_DIR.parent)
    assert runner.main(["--summary", str(results)]) == 0
    assert "website row" not in capsys.readouterr().out
    assert runner.main(["--summary", str(results), "--website-row"]) == 0
    assert "website row (suggested): " in capsys.readouterr().out


def test_catalogue_is_current() -> None:
    """docs/reference/catalogue.md is what the generator writes from the scenario
    files now in the repository, and every scenario and step is in it."""
    from decoder_railcom import catalogue

    scenarios = [load(p) for p in SCENARIOS]
    generated = catalogue.build(scenarios)
    committed = (
        SCENARIO_DIR.parent / "docs" / "reference" / "catalogue.md"
    ).read_text()
    assert committed == generated, "run python -m decoder_railcom.catalogue"
    for sc in scenarios:
        assert f"### `{sc.name}`" in generated
        for st in sc.steps:
            assert f"**{st.id}** " in generated


def test_clause_index_is_current() -> None:
    """docs/reference/clause-index.md is what the generator writes from the
    scenario files now in the repository."""
    from decoder_railcom import clause_index

    scenarios = [load(p) for p in SCENARIOS]
    generated = clause_index.build(scenarios)
    committed = (
        SCENARIO_DIR.parent / "docs" / "reference" / "clause-index.md"
    ).read_text()
    assert committed == generated, "run python -m decoder_railcom.clause_index"
    # Numeric order: 5.1.10 after 5.1.2; tables and annexes last.
    keyed = sorted(
        ["5.1.10", "Table 6", "5.1.2", "Annex D", "5.1"], key=clause_index.clause_key
    )
    assert keyed == ["5.1", "5.1.2", "5.1.10", "Annex D", "Table 6"]


# -- unless, and a decoder with a fixed page pointer --


def _unless_steps() -> list[dict[str, object]]:
    """A check read of CV8 for 145, a step that is to run unless the
    check passed, and a step after it."""
    cite = [{"document": "RCN-217 2025-11-24", "clause": "5.1.1", "item": "i"}]
    return [
        {
            "name": "check",
            "send": {"packet": "$A E4 07 00", "repeat": 1},
            "expect": {"ch2": "{DG}*{SYM:0,91}{DG}*"},
            "cutout_window": 1,
            "cites": cite,
            "level": "optional",
        },
        {
            "name": "act",
            "unless": "check",
            "send": {"packet": "$A E4 06 00", "repeat": 1},
            "expect": {"ch2": "{DG}*{SYM:0,*}{DG}*"},
            "cutout_window": 1,
            "cites": cite,
            "level": "mandatory",
        },
        {
            "name": "after",
            "send": {"packet": "$A E4 1C 00", "repeat": 1},
            "expect": {"ch2": "{DG}*{SYM:0,*}{DG}*"},
            "cutout_window": 1,
            "cites": cite,
            "level": "mandatory",
        },
    ]


def _unless_script(check_ch2: str) -> dict[bytes, list[Cutout]]:
    """Replies for `_unless_steps`: `check_ch2` to the check read, a
    value to the other two reads."""
    v = PARAMS.values()
    read8, act, after = (
        build_packet(Send(f"$A E4 {cv} 00", 1), v) for cv in ("07", "06", "1C")
    )
    return {
        read8: [cut(read8, "", check_ch2)],
        act: [cut(act, "", _pom(5))],
        after: [cut(after, "", _pom(14))],
    }


@pytest.mark.parametrize(
    ("ch2", "check", "act"),
    [
        (_pom(145), PASS, NOT_RUN),
        (_pom(144), ABSENT, PASS),  # another value
        ("0F3C", ABSENT, PASS),  # ACK then NACK
        ("", NO_REPLY, PASS),  # no reply
    ],
)
def test_unless_runs_a_step_only_when_the_check_did_not_pass(
    tmp_path: Path, ch2: str, check: str, act: str
) -> None:
    sc = load(_write_scenario(tmp_path / "u.json", _unless_steps(), "rcn-217/pom"))
    v = PARAMS.values()
    act_packet = build_packet(Send("$A E4 06 00", 1), v)
    ctl = FakeController(_unless_script(ch2), SPEED_ANSWERS)
    results = run_scenario(ctl, sc, PARAMS)
    assert [r.verdict for r in results] == [check, act, PASS]
    sent = [p for p, _ in ctl.sent]
    assert (act_packet in sent) == (act != NOT_RUN)
    if act == NOT_RUN:
        assert results[1].detail == "unless 'check', which passed"
        summary = runner.summarise([{"steps": [runner.step_json(r) for r in results]}])
        assert summary["not_run"] == {"unless": 1}
        assert runner.not_run_reason(results[1].detail) == "unless"


def test_unless_must_name_an_earlier_step(tmp_path: Path) -> None:
    steps = _unless_steps()
    steps[1]["unless"] = "after"
    with pytest.raises(ScenarioError, match="unless 'after', not an earlier step"):
        load(_write_scenario(tmp_path / "u.json", steps, "rcn-217/pom"))


def test_a_check_that_fails_is_not_an_unconfirmed_restore(tmp_path: Path) -> None:
    # Both steps always: a check that does not pass is no warning, but
    # a restore after it that does not pass still is.
    steps = _unless_steps()[:2]
    for s in steps:
        s["always"] = True
    steps[1]["expect"] = {"ch2": "{DG}*{SYM:0,*}{DG}*"}  # a value, not silence
    sc = load(_write_scenario(tmp_path / "u.json", steps, "rcn-217/pom"))
    read8 = build_packet(Send("$A E4 07 00", 1), PARAMS.values())
    act_packet = build_packet(Send("$A E4 06 00", 1), PARAMS.values())
    script = {read8: [cut(read8, "", "0F3C")], act_packet: [cut(act_packet)]}
    results = run_scenario(FakeController(script, SPEED_ANSWERS), sc, PARAMS)
    assert [r.verdict for r in results] == [ABSENT, NO_REPLY]
    checks = {"check"}
    assert [runner.unconfirmed_restore(r, checks) for r in results] == [False, True]
    steps_json = [runner.step_json(r) for r in results]
    assert steps_json[1]["unless"] == "check"
    summary = runner.summarise([{"name": "u", "steps": steps_json}])
    assert [r["step"] for r in summary["restore_unconfirmed"]] == ["act"]


def test_a_check_that_passes_only_on_a_retry_leaves_the_step_to_run(
    tmp_path: Path,
) -> None:
    # One copy of the check read draws ACK then NACK, three copies the
    # value: the check is ABSENT with a retry that passed, a doubt, so
    # the step after it is sent.
    read8 = build_packet(Send("$A E4 07 00", 1), PARAMS.values())

    class AnswersThreeCopies(FakeController):
        def send(self, packet: bytes, repeat: int) -> None:
            if packet == read8:
                ch2 = _pom(145) if repeat >= 3 else "0F3C"
                self.script[read8] = [cut(read8, "", ch2)]
            super().send(packet, repeat)

    sc = load(_write_scenario(tmp_path / "u.json", _unless_steps(), "rcn-217/pom"))
    ctl = AnswersThreeCopies(_unless_script("0F3C"), SPEED_ANSWERS)
    results = run_scenario(ctl, sc, PARAMS, retry=config.Retry())
    assert results[0].verdict == ABSENT
    assert [(r.repeat, r.verdict) for r in results[0].retries] == [(3, PASS)]
    assert results[1].verdict == PASS and results[1].sent is not None


def test_a_check_that_did_not_run_leaves_the_step_to_run(tmp_path: Path) -> None:
    # The check needs a step that did not pass, so it is NOT_RUN: a
    # doubt, and the step after it is sent.
    gate = dict(_unless_steps()[2], name="gate", level="optional")
    gate["expect"] = {"ch2": "{DG}*{SYM:0,FF}{DG}*"}
    check, act, after = _unless_steps()
    check["needs"] = "gate"
    steps = [gate, check, act, after]
    sc = load(_write_scenario(tmp_path / "u.json", steps, "rcn-217/pom"))
    ctl = FakeController(_unless_script(_pom(145)), SPEED_ANSWERS)
    results = run_scenario(ctl, sc, PARAMS)
    assert [r.verdict for r in results] == [ABSENT, NOT_RUN, PASS, PASS]
    assert results[2].sent is not None


def test_a_check_that_is_an_error_leaves_an_always_step_to_run(
    tmp_path: Path,
) -> None:
    # The station refuses the check read: ERROR stops the scenario, and
    # the always step after the check is still sent.
    steps = _unless_steps()
    for s in steps[:2]:
        s["always"] = True
    sc = load(_write_scenario(tmp_path / "u.json", steps, "rcn-217/pom"))
    read8 = build_packet(Send("$A E4 07 00", 1), PARAMS.values())
    ctl = FakeController(_unless_script(_pom(145)), SPEED_ANSWERS, refuse={read8})
    results = run_scenario(ctl, sc, PARAMS)
    assert [r.verdict for r in results] == [ERROR, PASS, NOT_RUN]
    assert results[1].sent is not None


class FixedPointerDecoder(CvDecoder):
    """The model decoder with a fixed page pointer, as RCN-225 2.1
    allows for a decoder that needs only one block: CV31 and CV32 hold
    POINTER and answer every write to them, POM or short form, with
    ACK then NACK and no change."""

    POINTER = (0, 255)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.cv[31], self.cv[32] = self.POINTER

    def _cv_reply(self, p: bytes, repeat: int) -> str | None:
        short_form = p[1] == 0xF5 and len(p) == 4
        pointer_write = len(p) == 4 and p[1] in (0xE8, 0xEC) and p[2] in (0x1E, 0x1F)
        if short_form or pointer_write:
            return "0F3C"
        return super()._cv_reply(p, repeat)


def _pointer_writes(packets: list[bytes]) -> int:
    """How many POM byte writes to CV31 or CV32 are among `packets`."""
    return sum(1 for p in packets if p[1] == 0xEC and p[2] in (0x1E, 0x1F))


# Verdicts on the decoder fixed at 0, 255, by step id. The pointer writes
# are ABSENT; the read-backs decide whether the page steps run; the
# restores are not sent, since the pointer never changed.
FIXED_POINTER_VERDICTS: dict[str, dict[int, str]] = {
    "paging-window": {
        **dict.fromkeys(range(1, 6), PASS),
        6: ABSENT, 7: ABSENT, 11: PASS, 12: ABSENT, 8: NOT_RUN,
        13: PASS, 15: PASS, 9: NOT_RUN, 14: PASS, 16: PASS, 10: NOT_RUN,
    },
    "capability-page-pom": {
        **dict.fromkeys(range(1, 5), PASS),
        5: ABSENT, 6: ABSENT, 15: PASS, 16: ABSENT,
        **dict.fromkeys(range(7, 13), NOT_RUN),
        17: PASS, 19: PASS, 13: NOT_RUN, 18: PASS, 20: PASS, 14: NOT_RUN,
    },
    "pom-railcom-block": {
        **dict.fromkeys(range(1, 6), PASS),
        6: ABSENT, 7: ABSENT, 8: ABSENT, 15: PASS, 16: PASS,
        14: PASS, 9: PASS, 10: PASS, 11: PASS,
        17: PASS, 19: PASS, 12: NOT_RUN, 18: PASS, 20: PASS, 13: NOT_RUN,
    },
    "pom-readonly-write": {
        **dict.fromkeys(range(1, 5), PASS),
        5: ABSENT, 6: ABSENT, 13: PASS, 14: PASS,
        7: PASS, 8: PASS, 9: PASS, 10: PASS,
        15: PASS, 17: PASS, 11: NOT_RUN, 16: PASS, 18: PASS, 12: NOT_RUN,
    },
    "pom-short-form-single-copy": {
        **dict.fromkeys(range(1, 8), PASS),
        10: PASS, 12: PASS, 8: NOT_RUN, 11: PASS, 13: PASS, 9: NOT_RUN,
    },
}  # fmt: skip


def _by_id(results: list[runner.StepResult]) -> dict[int, str]:
    return {int(r.step.id.rsplit("-", 1)[1]): r.verdict for r in results}


def _assert_no_restore_warning(sc_name: str, results: list[runner.StepResult]) -> None:
    sc = load(scenario_path(sc_name))
    checks = {s.unless for s in sc.steps if s.unless is not None}
    assert not any(runner.unconfirmed_restore(r, checks) for r in results)
    steps = [runner.step_json(r) for r in results]
    summary = runner.summarise([{"name": sc_name, "steps": steps}])
    assert summary["restore_unconfirmed"] == []


@pytest.mark.parametrize("name", sorted(FIXED_POINTER_VERDICTS))
def test_pointer_scenarios_on_a_decoder_with_a_fixed_page_pointer(name: str) -> None:
    sc = load(scenario_path(name))
    ctl = FixedPointerDecoder({}, SPEED_ANSWERS)
    params = RunParams(3, 0x1234, 0x4321, 0x40, benign_cv=105)
    results = run_scenario(ctl, sc, params, FACTS, retry=config.Retry())
    assert _by_id(results) == FIXED_POINTER_VERDICTS[name], [
        (r.step.id, r.verdict, r.detail) for r in results
    ]
    # Every write to CV31 or CV32 came from a pointer-setting step, none
    # from an always step: the restores were never sent.
    assert not any(
        r.step.always and r.sent is not None and _pointer_writes([r.sent])
        for r in results
    )
    from_steps = [r.sent for r in results if r.sent is not None and not r.step.always]
    assert _pointer_writes([p for p, _ in ctl.sent]) == _pointer_writes(from_steps)
    for r in results:
        if r.step.unless is not None:
            assert r.verdict == NOT_RUN and r.detail.startswith("unless ")
    _assert_no_restore_warning(name, results)
    assert (ctl.cv[31], ctl.cv[32]) == (0, 255)


def test_readonly_write_on_a_pointer_fixed_at_page_zero() -> None:
    # The decoder holds page 0, 0, not the RailCom block: the block steps
    # are NOT_RUN, so $R128 is never captured and the always step that
    # writes it back is NOT_RUN too; the pointer checks are still reached.
    class PageZero(FixedPointerDecoder):
        POINTER = (0, 0)

    sc = load(scenario_path("pom-readonly-write"))
    ctl = PageZero({}, SPEED_ANSWERS)
    params = RunParams(3, 0x1234, 0x4321, 0x40, benign_cv=105)
    results = run_scenario(ctl, sc, params, FACTS, retry=config.Retry())
    assert _by_id(results) == {
        **dict.fromkeys(range(1, 5), PASS),
        5: ABSENT, 6: ABSENT, 13: PASS, 14: ABSENT,
        7: NOT_RUN, 8: NOT_RUN, 9: NOT_RUN, 10: NOT_RUN,
        15: PASS, 17: PASS, 11: NOT_RUN, 16: PASS, 18: PASS, 12: NOT_RUN,
    }  # fmt: skip
    assert "$R128" in _by_id_detail(results)[10]
    _assert_no_restore_warning(sc.name, results)


def _by_id_detail(results: list[runner.StepResult]) -> dict[int, str]:
    return {int(r.step.id.rsplit("-", 1)[1]): r.detail for r in results}


@pytest.mark.parametrize(
    "name",
    ["paging-window", "capability-page-pom", "pom-railcom-block", "pom-readonly-write"],
)
def test_pointer_restored_from_a_page_no_scenario_selects(name: str) -> None:
    # With the pointer at 1, 7 every scenario changes both CVs, so both
    # checks are ABSENT and both restores are sent and pass.
    class Elsewhere(CvDecoder):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            self.cv[31], self.cv[32] = 1, 7

    sc = load(scenario_path(name))
    ctl = Elsewhere({}, SPEED_ANSWERS)
    start = dict(ctl.cv)
    params = RunParams(3, 0x1234, 0x4321, 0x40, benign_cv=105)
    results = run_scenario(ctl, sc, params, FACTS)
    checks = {s.unless for s in sc.steps if s.unless is not None}
    assert len(checks) == 2
    for r in results:
        if r.step.name in checks:
            assert r.verdict == ABSENT, (r.step.id, r.verdict)
        if r.step.unless is not None:
            assert r.verdict == PASS and r.sent is not None, (r.step.id, r.verdict)
    _assert_no_restore_warning(name, results)
    assert ctl.cv == start


class LateReads(CvDecoder):
    """The model decoder, which from the first write to CV32 on answers
    a single copy of a POM read one read late: the cutouts of a read
    hold the value of the read before it, or an ACK where there was
    none. RCN-217 5.1.1 lets a value come in a later cutout."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.late = False
        self.pending: str | None = None

    def _cv_reply(self, p: bytes, repeat: int) -> str | None:
        reply = super()._cv_reply(p, repeat)
        pom = len(p) == 4 and p[1] >> 4 == 0xE
        if pom and p[1] & 0xFC == 0xEC and p[2] == 0x1F:
            self.late = True
        if not (self.late and pom and p[1] & 0xFC == 0xE4 and repeat == 1):
            return reply
        stale, self.pending = self.pending, reply
        return stale or "0F"


@pytest.mark.parametrize(
    "name",
    ["paging-window", "capability-page-pom", "pom-railcom-block", "pom-readonly-write"],
)
def test_a_late_value_of_another_cv_does_not_stop_a_restore(name: str) -> None:
    # The first read of CV32 before the restore holds the late value of
    # CV31, 0, which is also the original value of CV32. It is not
    # judged. The second read holds CV32 itself, so a pointer the
    # scenario changed is written back.
    sc = load(scenario_path(name))
    ctl = LateReads({}, SPEED_ANSWERS)
    start = dict(ctl.cv)
    params = RunParams(3, 0x1234, 0x4321, 0x40, benign_cv=105)
    results = run_scenario(ctl, sc, params, FACTS)
    assert ctl.late
    assert ctl.cv == start, [(r.step.id, r.verdict, r.detail) for r in results]


class FixedPointerAsRecorded(FixedPointerDecoder):
    """The fixed pointer with the replies one decoder gave: the pointer
    is 0, 255, two copies of the short form draw a NACK alone and one
    copy draws nothing, and the page holds a value at byte 0 only, so
    a read or write of any other byte draws ACK then NACK."""

    def _get(self, where: tuple[str, int]) -> int | None:
        kind, i = where
        if kind == "blk":
            return {0: 2}.get(i)
        return super()._get(where)

    def _cv_reply(self, p: bytes, repeat: int) -> str | None:
        if p[1] == 0xF5 and len(p) == 4:
            return "3C" if repeat >= self.copies else None
        return super()._cv_reply(p, repeat)


# What differs from FIXED_POINTER_VERDICTS: the decoder holds page
# 0, 255 but not the RailCom block, so the block steps run and fail,
# and the read-only write has no value to work on.
AS_RECORDED_VERDICTS: dict[str, dict[int, str]] = {
    "pom-railcom-block": {9: FAIL, 10: FAIL},
    "pom-readonly-write": {7: FAIL, 8: NOT_RUN, 9: NOT_RUN, 10: NOT_RUN},
}


def _assert_no_restore_sent(ctl: CvDecoder, results: list[runner.StepResult]) -> None:
    """Every write to CV31 or CV32 came from a pointer-setting step,
    none from an always step."""
    from_steps = [r.sent for r in results if r.sent is not None and not r.step.always]
    assert _pointer_writes([p for p, _ in ctl.sent]) == _pointer_writes(from_steps)


@pytest.mark.parametrize("name", sorted(FIXED_POINTER_VERDICTS))
def test_pointer_scenarios_on_a_fixed_pointer_as_one_decoder_answered(
    name: str,
) -> None:
    sc = load(scenario_path(name))
    ctl = FixedPointerAsRecorded({}, SPEED_ANSWERS)
    params = RunParams(3, 0x1234, 0x4321, 0x40, benign_cv=105)
    results = run_scenario(ctl, sc, params, FACTS, retry=config.Retry())
    expected = FIXED_POINTER_VERDICTS[name] | AS_RECORDED_VERDICTS.get(name, {})
    assert _by_id(results) == expected, [
        (r.step.id, r.verdict, r.detail) for r in results
    ]
    _assert_no_restore_sent(ctl, results)
    _assert_no_restore_warning(name, results)
    assert (ctl.cv[31], ctl.cv[32]) == (0, 255)


class LateFixedPointer(LateReads, FixedPointerDecoder):
    """A fixed pointer on a decoder that answers reads one read late."""


@pytest.mark.parametrize(
    "name",
    ["paging-window", "capability-page-pom", "pom-railcom-block", "pom-readonly-write"],
)
def test_a_late_value_sends_no_restore_to_a_fixed_pointer(name: str) -> None:
    # The first read before each restore takes in the late value of
    # the read before it. The second holds the CV itself, unchanged.
    sc = load(scenario_path(name))
    ctl = LateFixedPointer({}, SPEED_ANSWERS)
    params = RunParams(3, 0x1234, 0x4321, 0x40, benign_cv=105)
    results = run_scenario(ctl, sc, params, FACTS)
    assert ctl.late
    _assert_no_restore_sent(ctl, results)
    _assert_no_restore_warning(name, results)
