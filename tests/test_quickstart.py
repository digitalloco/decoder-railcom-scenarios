"""The quickstart front end and the identification step, offline."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, ClassVar

import pytest
from fake_controller import FakeController, cut
from test_runner import FACTS, SPEED, SPEED_ANSWERS, SimpleDecoder, _bundle, _pom

from decoder_railcom import config, identify, quickstart, runner
from decoder_railcom.code import CODE
from decoder_railcom.scenario import RunParams, load

ROOT = Path(__file__).parents[1]


@pytest.fixture(autouse=True)
def no_reply_time(monkeypatch: pytest.MonkeyPatch) -> None:
    """The fake controller is not timed, so a read it does not answer
    must not be watched for the real reply time."""
    monkeypatch.setattr(runner, "REPLY_TIME_S", 0.0)


class IdentityDecoder(SimpleDecoder):
    """SimpleDecoder with CV1 = 3, CV7 = 5, CV65 = 35, CV28 = 0x83 and
    an ID15 answer to LOGON_ENABLE ALL."""

    CVS: ClassVar[dict[int, int]] = {1: 3, 7: 5, 8: 145, 28: 0x83, 65: 35}

    def __init__(self, *args: Any, **kw: Any) -> None:
        super().__init__(*args, **kw)
        self.cvs = dict(self.CVS)

    def send(self, packet: bytes, repeat: int) -> None:
        if packet[0] == 3 and packet[1] & 0xFC == 0xE4:
            cv = ((packet[1] & 3) << 8 | packet[2]) + 1
            value = self.cvs.get(cv)
            ch2 = "0F" if value is None else _pom(value)
            self.script[packet] = [cut(packet, "A3AC", ch2)] * repeat
            FakeController.send(self, packet, 1)
            return
        if packet[:2] == b"\xfe\xff":
            ch1, ch2 = _bundle(bytes.fromhex("F0910A1B2C3D"))
            self.script[packet] = [cut(packet, ch1, ch2)]
            FakeController.send(self, packet, 1)
            return
        super().send(packet, repeat)


def test_identify_reads_the_decoder() -> None:
    ctl = IdentityDecoder({}, SPEED_ANSWERS)
    ident = identify.identify(ctl, 3, config.Retry())
    assert (ident.cv1, ident.cv7, ident.cv8) == (3, 5, 145)
    # CV17 and CV18 are not in the model: no value, no fault.
    assert (ident.cv17, ident.cv18) == (None, None)
    assert ident.cv28 == 0x83 and ident.facts == {
        "cv28_bit2": False,
        "cv28_bit3": False,
        "cv28_bit4": False,
    }
    assert ident.did == "091:0A1B2C3D" and ident.maker_id == 145
    assert ident.notes == []
    # The scenario's last step cycled the track after the LOGON_ENABLE.
    assert ctl.power_cuts == [2.0]
    text = "\n".join(ident.lines())
    assert "CV8 145 (maker), CV7 5 (version)" in text
    assert "DCC-A id 091:0A1B2C3D" in text
    # The scenario's step lines are kept for the log.
    assert any("read CV8" in line for line in ident.log_lines)


def test_identify_notes_a_cv1_mismatch_and_needs_cv8() -> None:
    ctl = IdentityDecoder({}, SPEED_ANSWERS)
    ctl.cvs[1] = 7
    ident = identify.identify(ctl, 3)
    assert ident.cv1 == 7 and any("CV1 is 7, not 3" in n for n in ident.notes)
    silent = FakeController({}, SPEED_ANSWERS)
    with pytest.raises(identify.IdentifyError, match="no reply to a CV8 read"):
        identify.identify(silent, 3)
    # The station refuses the CV8 read: the step is an ERROR, reported as such.
    refusing = FakeController({}, SPEED_ANSWERS, refuse={bytes.fromhex("03E40700")})
    with pytest.raises(
        identify.IdentifyError, match="station fault before the decoder"
    ):
        identify.identify(refusing, 3)


def test_identify_scenario_goes_on_without_optional_values() -> None:
    """Only CV8 answers: the optional captures draw nothing, the
    scenario still runs to its power cut, and nothing is NOT_RUN."""
    sc = load(ROOT / "scenarios/rcn-225/identity/identify.json")
    read_cv8 = bytes.fromhex("03E40700")
    ctl = FakeController({read_cv8: [cut(read_cv8, "A3AC", _pom(145))]}, SPEED_ANSWERS)
    results = runner.run_scenario(ctl, sc, RunParams(3, 1, 2, 3))
    assert [r.verdict for r in results][:1] == [runner.PASS]
    assert all(r.verdict != runner.NOT_RUN for r in results)
    assert results[0].captured == {"C8": "91"}
    assert all(r.captured == {} for r in results[1:])
    assert "no cv value to capture as $C7" in results[1].detail
    assert ctl.power_cuts == [2.0]
    assert runner.step_json(results[0])["captured"] == {"C8": "91"}


def test_optional_capture_may_not_feed_an_always_step(tmp_path: Path) -> None:
    raw = json.loads((ROOT / "scenarios/rcn-225/identity/identify.json").read_text())
    raw["name"] = "bad-restore"
    for i, st in enumerate(raw["steps"], start=1):
        st["id"] = f"bad-restore-{i:02d}"
    raw["steps"].append(
        {
            "id": "bad-restore-09",
            "name": "write CV7 back",
            "send": {"packet": "$A EC 06 $C7", "repeat": 2},
            "expect": {"ch2": "{DG}*{SYM:0,$C7}{DG}*"},
            "cutout_window": 10,
            "cites": raw["steps"][1]["cites"],
            "level": "mandatory",
            "always": True,
        }
    )
    folder = tmp_path / "rcn-225" / "identity"
    folder.mkdir(parents=True)
    path = folder / "bad-restore.json"
    path.write_text(json.dumps(raw))
    with pytest.raises(Exception, match="captured by an optional step"):
        load(path)


def test_select_by_name_area_standard_and_path() -> None:
    assert [sc.name for sc in quickstart.select(["pom-read"])] == ["pom-read"]
    logon = quickstart.select(["rcn-218/logon"])
    assert len(logon) == 8 and {sc.area for sc in logon} == {"logon"}
    assert quickstart.select(["logon"]) == logon
    assert len(quickstart.select(["rcn-225"])) == 4
    assert len(quickstart.select([])) == 79
    by_path = quickstart.select([str(ROOT / "scenarios/rcn-217/pom/pom-read.json")])
    assert [sc.name for sc in by_path] == ["pom-read"]
    with pytest.raises(Exception, match="no scenario, area or standard"):
        quickstart.select(["nonsense"])


def test_slow_scenarios_are_left_out_by_default_and_run_last_with_slow() -> None:
    all_ = quickstart.select([])
    slow = [sc.name for sc in all_ if sc.slow]
    assert slow == ["reply-soak", "dyn-variables", "dcca-address-sweep"]
    run, left_out = quickstart.order_slow(all_, include=False)
    assert [sc.name for sc in left_out] == slow and not any(sc.slow for sc in run)
    run, left_out = quickstart.order_slow(all_, include=True)
    assert left_out == [] and [sc.name for sc in run[-3:]] == slow
    assert len(run) == len(all_)


def test_find_port_takes_the_given_one() -> None:
    assert quickstart.find_port("/dev/ttyACM0") == "/dev/ttyACM0"


def test_counts_and_summary_lines() -> None:
    sc = load(ROOT / "scenarios/rcn-217/channel-2/speed-dyn.json")
    ctl = SimpleDecoder({}, SPEED_ANSWERS)
    params = RunParams(3, 1, 2, 3)
    results = runner.run_scenario(ctl, sc, params, FACTS)
    assert quickstart.counts_line(results).startswith("PASS ")
    run: dict[str, Any] = {
        "scenarios": [
            {
                "name": sc.name,
                "standard": sc.standard,
                "area": sc.area,
                "steps": [runner.step_json(r) for r in results],
            }
        ]
    }
    run["scenarios"][0]["steps"][0]["verdict"] = runner.FAIL
    text = "\n".join(quickstart.summary_lines(run))
    assert (
        "rcn-217/channel-2" in text
        and "mandatory failures: 1 steps in 1 groups" in text
    )
    assert "cites: RCN-217" in text and "after 033F95" in text and "ID 1 = 0x00" in text


def test_invariant_summary_counts_cutouts_and_names_every_detail() -> None:
    def finding(cutout: int, sub: int) -> dict[str, Any]:
        return {
            "cutout": cutout,
            "rule": "R217-57",
            "detail": f"DYN subindex {sub} is reserved",
            "advisory": False,
        }

    def step(n: int, cutout: int) -> dict[str, Any]:
        return {
            "id": f"dyn-{n:02d}",
            "verdict": runner.PASS,
            "level": "optional",
            "invariants": [finding(cutout, 24), finding(cutout, 25)],
        }

    # Two findings in each of three cutouts: three cutouts, both
    # subindexes named.
    run: dict[str, Any] = {
        "scenarios": [
            {
                "name": "dyn",
                "standard": "rcn-217",
                "area": "dyn",
                "steps": [step(1, 2), step(2, 5), step(3, 10)],
            }
        ]
    }
    text = "\n".join(quickstart.summary_lines(run))
    assert (
        "R217-57: DYN subindex 24 is reserved; DYN subindex 25 is reserved: "
        "3 cutouts, first in dyn"
    ) in text


def test_describe_cutout_bytes() -> None:
    from decoder_railcom.runner import describe

    assert describe(bytes.fromhex("A3AC"), bytes.fromhex("5A99AC5AB45C")) == (
        "ID 1 = 0x00, DYN 0 = 8, DYN 27 = 17"
    )
    assert describe(b"", bytes.fromhex("A9B4")) == "ID 0 = 0x91"
    assert describe(b"", bytes.fromhex("0F0F")) == "ACK x2"
    assert (
        describe(bytes.fromhex("3C3C"), bytes.fromhex("3C" * 6))
        == "ch1 NACK NACK, NACK x6"
    )
    assert describe(b"", b"") == "silent"
    bundled = bytes.fromhex("2E33ACAC69D44E39")
    assert describe(bundled[:2], bundled[2:]).startswith("ID 13 bundled 0x")


class InterruptingController(IdentityDecoder):
    """Answers a CV105 read, then raises KeyboardInterrupt on the second
    step's send, as Ctrl-C during a step would. The idle and speed
    packets the runner feeds in between are not steps' sends."""

    def __init__(self, *args: Any, **kw: Any) -> None:
        super().__init__(*args, **kw)
        self.cvs[105] = 0x12
        self.raised = False

    def send(self, packet: bytes, repeat: int) -> None:
        fed = (bytes([0xFF, 0x00]), SPEED)
        if packet not in fed and len(self.own_sends()) == 1 and not self.raised:
            self.raised = True
            raise KeyboardInterrupt
        super().send(packet, repeat)


def test_interrupt_runs_the_restores_and_leaves_complete_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # pom-write-benign writes CV105 and restores it in always steps.
    sc = load(ROOT / "scenarios/rcn-217/pom/pom-write-benign.json")
    ctl = InterruptingController({}, SPEED_ANSWERS)
    params = RunParams(3, 1, 2, 3, benign_cv=105)
    with pytest.raises(runner.Interrupted) as e:
        runner.run_scenario(ctl, sc, params)
    results = e.value.results
    assert len(results) == len(sc.steps)
    interrupted = [r for r in results if r.detail == "interrupted by the user"]
    assert interrupted and interrupted[0].step is sc.steps[1]
    # The always steps after the interruption were sent, not skipped.
    always = [r for r in results if r.step.always]
    assert always and all(r.sent is not None for r in always)
    # run_suite records the interruption, writes the files and returns 130.
    ctl = InterruptingController({}, SPEED_ANSWERS)
    dec = config.Decoder(address=3, benign_cv=105)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    status = runner.run_suite(
        [sc], ctl, dec, config.Retry(0), "full", run_dir, 1, runner.Reporter()
    )
    assert status == 130
    run = json.loads((run_dir / "results.json").read_text())
    assert run["interrupted"] == "pom-write-benign" and "summary" in run
    assert run["harness"].startswith("0.")
    assert (run_dir / "vectors.jsonl").exists()
    assert "interrupted during pom-write-benign" in capsys.readouterr().out


def test_reporter_writes_the_log_and_keeps_detail_off_a_quiet_console(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "log.txt"
    with open(log, "w") as f:
        quiet = runner.Reporter(console=False, log=f)
        quiet.line("header")
        quiet.detail("a step")
    assert log.read_text() == "header\na step\n"
    assert capsys.readouterr().out == "header\n"
    assert bytes.fromhex("033F95") == SPEED
    assert CODE[0] == 0xAC


def test_quiet_reporter_shows_progress_on_a_terminal(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sc = load(ROOT / "scenarios/rcn-217/pom/pom-write-benign.json")
    with open(tmp_path / "log.txt", "w") as f:
        rep = quickstart.QuietReporter(f, live=True)
        rep.TICK_S = 0.05
        rep.scenario_start(sc)
        rep.step(runner.StepResult(sc.steps[0], runner.PASS))
        rep.progress(5, 10)  # half way through the second step's window
        time.sleep(0.2)
        rep.scenario_done(sc, [runner.StepResult(sc.steps[0], runner.PASS)])
    out = capsys.readouterr().out
    assert "<*" in out and "-> 0 s" in out
    # 1.5 of 8 steps is three of the sixteen bar characters.
    assert "<***-------------> 0 s" in out
    assert out.endswith("\n") and "PASS 1" in out.splitlines()[-1]
    # Off a terminal the line is printed once, without progress.
    with open(tmp_path / "log.txt", "w") as f:
        rep = quickstart.QuietReporter(f, live=False)
        rep.scenario_start(sc)
        rep.scenario_done(sc, [])
    assert "\r" not in capsys.readouterr().out


def test_a_scenario_that_did_not_run_says_why_on_its_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # The quick start gives no missing_cv, so the missing-CV scenarios
    # cannot run; the console line carries the reason from the results.
    sc = load(ROOT / "scenarios/rcn-217/pom/pom-missing-cv.json")
    params = RunParams(3, 0x1234, 0x4321, 0x40)
    results = runner.run_scenario(FakeController({}, SPEED_ANSWERS), sc, params)
    assert all(r.verdict == runner.NOT_RUN for r in results)
    with open(tmp_path / "log.txt", "w") as f:
        rep = quickstart.QuietReporter(f, live=False)
        rep.scenario_start(sc)
        rep.scenario_done(sc, results)
    line = capsys.readouterr().out.splitlines()[-1]
    assert line.endswith(
        "NOT_RUN 2  <- needs the number of a CV the decoder does not have "
        "(missing_cv in decoder-railcom.toml)"
    )
    # A reason that is not a profile value is shown as recorded.
    assert quickstart.plain_reason("needs 'x', which was FAIL") == (
        "needs 'x', which was FAIL"
    )
