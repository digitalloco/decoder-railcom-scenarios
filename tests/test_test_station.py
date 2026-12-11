"""The test-station driver against a station in software, the wire
log, and replay of a recorded wire log."""

from __future__ import annotations

import io
import json
import socket
import time
from pathlib import Path
from typing import ClassVar

import pytest
from fake_controller import cut
from fake_station import FakeLink, FakeStation, serve_tcp
from test_runner import (
    FACTS,
    PARAMS,
    SPEED_ANSWERS,
    _bundle,
    _pom,
    decoder_script,
    scenario_path,
)

from decoder_railcom import clock, quickstart, runner
from decoder_railcom.drivers import ControllerError, open_controller
from decoder_railcom.drivers.base import Controller, Cutout
from decoder_railcom.drivers.replay import ReplayLink
from decoder_railcom.drivers.test_station import TestStation, parse_record
from decoder_railcom.drivers.wire import WireLog, escape, read_log, unescape
from decoder_railcom.runner import ERROR, PASS, Reporter, run_scenario
from decoder_railcom.scenario import load

POM = bytes.fromhex("03E40000")


def station(fake: FakeStation) -> tuple[TestStation, FakeLink, io.StringIO]:
    log = io.StringIO()
    link = FakeLink(fake)
    return TestStation(link, WireLog(log)), link, log


def collect(ts: Controller, since: int, want: int) -> list[Cutout]:
    """Cutouts from `since` until `want` have come, or 2 s."""
    out: list[Cutout] = []
    end = time.monotonic() + 2.0
    while len(out) < want and time.monotonic() < end:
        got, since = ts.cutouts(since)
        out += got
        time.sleep(0.005)
    return out


def test_hello_and_the_idle_background() -> None:
    # The driver makes the idle packet the station's background: the
    # runner sends every packet to a decoder itself.
    fake = FakeStation()
    ts, link, _ = station(fake)
    assert ts.describe()["name"] == "Fake"
    assert ts.describe()["caps"] == "ID"
    assert "drive" not in ts.describe()
    assert fake.received[:2] == ["HELLO 1", "IDLE -"]
    ts.close()
    assert fake.received[-1] == "IDLE -"
    assert link.written[0] == b"HELLO 1\r\n"


def test_send_and_cutouts() -> None:
    reply = Cutout(POM, bytes.fromhex("A5A6"), bytes.fromhex("5A99"), False)
    fake = FakeStation({POM: [reply]})
    ts, _, _ = station(fake)
    since = ts.mark()
    ts.send(POM, 2)
    assert fake.received[-1] == "SEND 1 2 03E40000E7"
    got = [c for c in collect(ts, since, 8) if c.packet == POM]
    # Two copies, each with the scripted reply, XOR byte removed.
    assert got == [reply, reply]
    ts.close()


def test_record_parsing() -> None:
    seq, c = parse_record("C 7 3 03E40000E7 A5A6 - F t=99")
    assert seq == 7 and c == Cutout(POM, bytes.fromhex("A5A6"), b"", True)
    with pytest.raises(ValueError, match="XOR"):
        parse_record("C 7 3 03E40000E8 - - .")
    with pytest.raises(ValueError, match="7 fields"):
        parse_record("C 7 3 03E40000E7 - -")


def test_seq_wraps_and_gap_is_counted(capsys: pytest.CaptureFixture[str]) -> None:
    fake = FakeStation(seq=65530)
    ts, _, log = station(fake)
    since = ts.mark()
    got = collect(ts, since, 20)
    assert len(got) >= 20  # the cursor counted on past 65535
    assert ts.last > 65536
    fake.skip = 2
    collect(ts, ts.mark(), 3)
    assert ts.gaps == 1
    assert "seq gap" in log.getvalue()
    assert "seq gap" in capsys.readouterr().err
    ts.close()


def test_refusal_and_busy() -> None:
    fake = FakeStation(busy=1)
    ts, _, log = station(fake)
    ts.send(POM, 1)  # BUSY once, then sent again with the same id
    sends = [ln for ln in fake.received if ln.startswith("SEND")]
    assert sends == ["SEND 1 1 03E40000E7", "SEND 1 1 03E40000E7"]
    with pytest.raises(ControllerError, match="TOOLONG"):
        ts.send(bytes(16), 1)  # 17 bytes on the wire with the XOR byte
    with pytest.raises(ControllerError, match="1 to 255"):
        ts.send(POM, 0)
    assert "error: station refused" in log.getvalue()
    ts.close()


def test_fake_station_refuses_a_wrong_xor_byte() -> None:
    """A station that cannot send a wrong XOR byte answers BADXOR and
    sends nothing: no C record for the SEND, and the IDLE packet kept."""
    fake = FakeStation()
    assert fake.handle("SEND 1 1 03E40000E8") == [b"ERR SEND 1 BADXOR"]
    assert fake.handle("IDLE 033F94A9") == [b"ERR IDLE BADXOR"]
    assert fake.idle.packet == b"\xff\x00"
    assert fake.handle("IDLE FF00FF") == [b"OK IDLE"]
    assert fake.handle("SEND 2 1 03E40000E7")[0] == b"OK SEND 2"


def test_power_cut() -> None:
    fake = FakeStation()
    ts, _, _ = station(fake)
    ts.power_cut(0.5)
    assert fake.received[-1] == "PWR 500"
    ts.close()


def test_wire_log_keeps_bad_lines_exactly() -> None:
    fake = FakeStation()
    ts, link, log = station(fake)
    link.push(b"C 1 - zz\xfe\\ - - .")
    time.sleep(0.05)
    ts.close()
    text = log.getvalue()
    assert "< C 1 - zz\\xfe\\\\ - - ." in text
    assert "bad C record" in text
    assert unescape(escape(b"a\\b\x00\xff~")) == b"a\\b\x00\xff~"
    entries = read_log(text)
    assert (">", b"HELLO 1") in [(d, b) for _, d, b in entries]


def test_station_with_no_records_is_an_error() -> None:
    class Mute(FakeLink):
        def read_line(self, timeout: float) -> bytes | None:
            with self.lock:
                if self.out:
                    return self.out.popleft()
            time.sleep(timeout)
            return None

    ts = TestStation(Mute(FakeStation()))
    with pytest.raises(ControllerError, match="no C records"):
        ts.mark()
    ts.close()


def test_tcp_link() -> None:
    port, _ = serve_tcp(FakeStation())
    log = io.StringIO()
    ts = open_controller("test-station", "127.0.0.1", port, WireLog(log))
    since = ts.mark()
    ts.send(POM, 1)
    assert any(c.packet == POM for c in collect(ts, since, 6))
    ts.close()
    assert "> SEND 1 1 03E40000E7" in log.getvalue()


@pytest.fixture
def quick(monkeypatch: pytest.MonkeyPatch) -> None:
    """The fake station delivers at once, so the windows can be short."""
    monkeypatch.setattr(runner, "SEND_TIMEOUT_S", 1.0)
    monkeypatch.setattr(runner, "CUTOUT_TIMEOUT_S", 0.3)
    monkeypatch.setattr(runner, "PER_CUTOUT_S", 0.0)
    monkeypatch.setattr(runner, "REPLY_TIME_S", 0.0)


def test_runner_through_the_driver_and_replay(tmp_path: Path, quick: None) -> None:
    """pom-read through the real driver passes as it does on the fake
    controller; its wire log, replayed, gives the same verdicts."""
    sc = load(scenario_path("pom-read"))
    fake = FakeStation(decoder_script(PARAMS), SPEED_ANSWERS)
    path = tmp_path / "wire.log"
    with open(path, "w") as f:
        wire = WireLog(f)
        ts = TestStation(FakeLink(fake), wire)
        report = Reporter(console=False)
        report.wire = wire
        results = run_scenario(ts, sc, PARAMS, FACTS, None, report)
        ts.close()
    assert [r.verdict for r in results] == [PASS] * 5
    text = path.read_text()
    assert "# step pom-read" in text and "# mark " in text

    replayed = TestStation(ReplayLink(str(path)))
    again = run_scenario(replayed, sc, PARAMS, FACTS)
    replayed.close()
    assert [r.verdict for r in again] == [PASS] * 5


def test_a_run_through_the_fake_station_replays_line_for_line(
    tmp_path: Path, quick: None
) -> None:
    """The runner sends the whole stream, fed speed packets included,
    and the station sends nothing of its own but idle packets. The
    replay of the run sends the same lines in the same order."""
    names = ["pom-read", "speed-dyn"]
    path = tmp_path / "wire.log"
    with open(path, "w") as f:
        wire = WireLog(f)
        ts = TestStation(
            FakeLink(FakeStation(decoder_script(PARAMS), SPEED_ANSWERS)), wire
        )
        for name in names:
            run_scenario(ts, load(scenario_path(name)), PARAMS, FACTS)
        ts.close()
    again_path = tmp_path / "again.log"
    with open(again_path, "w") as f:
        replayed = TestStation(ReplayLink(str(path)), WireLog(f))
        for name in names:
            run_scenario(replayed, load(scenario_path(name)), PARAMS, FACTS)
        replayed.close()

    def host_lines(log: Path) -> list[bytes]:
        return [data for _, d, data in read_log(log.read_text()) if d == ">"]

    sent = host_lines(path)
    assert sent == host_lines(again_path)
    # The fed pairs: an idle packet, then the speed packet to address 3.
    sends = [line.split()[3] for line in sent if line.startswith(b"SEND")]
    assert b"FF00FF" in sends and b"033F95A9" in sends
    assert [line for line in sent if line.startswith(b"IDLE")] == [b"IDLE -"] * 2


def test_replay_reports_where_the_driver_differs(tmp_path: Path) -> None:
    path = tmp_path / "wire.log"
    with open(path, "w") as f:
        ts = TestStation(FakeLink(FakeStation()), WireLog(f))
        ts.mark()
        ts.send(POM, 1)
        ts.close()
    replayed = TestStation(ReplayLink(str(path)))
    with pytest.raises(ControllerError, match="recording has 'SEND 1 1 03E40000E7'"):
        replayed.send(bytes.fromhex("03E40100"), 1)


def test_power_up_wait(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """power_up_s is read from the profile (a whole number is a float)
    and the runner sleeps that long after a step's power cut."""
    from decoder_railcom import config

    path = tmp_path / "decoder-railcom.toml"
    path.write_text("[decoder.x]\npower_up_s = 2\n")
    assert config.load(path, "x").decoder.power_up_s == 2.0
    assert config.Decoder().power_up_s == 3.0

    slept: list[float] = []

    class Clock:  # the host clock's sleeps are recorded, not slept
        monotonic = staticmethod(time.monotonic)
        sleep = staticmethod(slept.append)

    monkeypatch.setattr(clock, "HOST", Clock)
    monkeypatch.setattr(runner, "SEND_TIMEOUT_S", 0.0)
    sc = load(scenario_path("track-search"))
    fake = FakeStation()
    ts = TestStation(FakeLink(fake))
    run_scenario(ts, sc, PARAMS, FACTS, None, Reporter(console=False), 2.5)
    ts.close()
    assert "PWR 1500" in fake.received and 2.5 in slept


class IdentityStation(FakeStation):
    """A fake station whose decoder at address 3 answers POM reads
    (CV1 = 3, CV7 = 5, CV8 = 145, CV28 = 0x83) and gives an ID15 to
    LOGON_ENABLE, enough for the quick start's identification."""

    CVS: ClassVar[dict[int, int]] = {1: 3, 7: 5, 8: 145, 28: 0x83}

    def handle(self, line: str) -> list[bytes]:
        f = line.split()
        if f and f[0] == "SEND":
            packet = bytes.fromhex(f[3])[:-1]  # without the XOR byte
            if packet[0] == 3 and len(packet) == 4 and packet[1] & 0xFC == 0xE4:
                cv = ((packet[1] & 3) << 8 | packet[2]) + 1
                value = self.CVS.get(cv)
                ch2 = "0F" if value is None else _pom(value)
                self.script[packet] = [cut(packet, "A3AC", ch2)]
            elif packet == bytes.fromhex("033F80"):
                # Answers after power-up, so the quick start's wait for
                # the decoder ends at once.
                self.script[packet] = [cut(packet, "A3AC")]
            elif packet[:2] == b"\xfe\xff":
                ch1, ch2 = _bundle(bytes.fromhex("F0910A1B2C3D"))
                self.script[packet] = [cut(packet, ch1, ch2)]
        return super().handle(line)


def test_quickstart_with_a_station(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """run_scenarios.py --station HOST:PORT identifies the decoder and
    runs a scenario through the test-station driver; wire.log holds the
    identification as well as the suite, and replaying it gives the
    same verdicts with no settings given."""
    monkeypatch.setattr(quickstart, "RUNS", tmp_path)

    class Clock:  # no long waits; the station answers at once. A replay
        # runs on the recording's clock, so the shortened sleeps must not
        # decide anything: the decoder answers at once after power-up.
        monotonic = staticmethod(time.monotonic)

        @staticmethod
        def sleep(s: float) -> None:
            time.sleep(min(s, 0.01))

    monkeypatch.setattr(clock, "HOST", Clock)
    monkeypatch.setattr(runner, "REPLY_TIME_S", 0.0)
    port, _ = serve_tcp(IdentityStation(answers=[cut(bytes.fromhex("033F95"))]))
    assert quickstart.station_address("pc:7") == ("pc", "7")
    assert quickstart.station_address("pc") == ("pc", "2561")
    assert quickstart.station_address("replay:r/wire.log:2") == (
        "replay:r/wire.log:2",
        "2561",
    )
    quickstart.main(["pom-read", "--station", f"127.0.0.1:{port}"])
    out = capsys.readouterr().out
    assert "Fake 0.1 at 127.0.0.1" in out
    run = next(tmp_path.glob("*-maker145-decoder"))
    wire = (run / "wire.log").read_text()
    assert "> HELLO 1" in wire and "# step identify" in wire
    assert "# step pom-read" in wire
    assert "# settings {" in wire

    capsys.readouterr()
    status = quickstart.main(["--station", f"replay:{run / 'wire.log'}"])
    again = next(p for p in tmp_path.glob("*-maker145-decoder*") if p != run)

    def verdicts(folder: Path) -> list[str]:
        data = json.loads((folder / "results.json").read_text())
        return [s["verdict"] for sc in data["scenarios"] for s in sc["steps"]]

    assert status == 0 and verdicts(again) == verdicts(run)
    assert "replay:" not in capsys.readouterr().err


def test_quickstart_keeps_the_wire_log_when_it_cannot_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A station that does not answer still leaves a wire log."""
    monkeypatch.setattr(quickstart, "RUNS", tmp_path)
    server = socket.create_server(("127.0.0.1", 0))  # accepts, never answers
    port = server.getsockname()[1]
    status = quickstart.main(["pom-read", "--station", f"127.0.0.1:{port}"])
    server.close()
    assert status == 2
    wire = next(tmp_path.glob("*-not-run")) / "wire.log"
    assert "> HELLO 1" in wire.read_text()


def test_lost_records_make_the_step_an_error(quick: None) -> None:
    """Records lost by the station during a step leave it unjudged; the
    steps around it are judged as usual."""

    class Lossy(FakeStation):
        lost_once = False

        def handle(self, line: str) -> list[bytes]:
            if line.startswith("SEND") and not self.lost_once:
                self.lost_once = True
                self.skip = 3
            return super().handle(line)

    sc = load(scenario_path("pom-read"))
    fake = Lossy(decoder_script(PARAMS), SPEED_ANSWERS)
    ts = TestStation(FakeLink(fake))
    results = run_scenario(ts, sc, PARAMS, FACTS)
    ts.close()
    assert results[0].verdict == ERROR and "lost 3 cutout" in results[0].detail
    assert [r.verdict for r in results[1:]] == [PASS] * 4
    assert ts.lost() == 3


def test_a_late_hello_answer_is_dropped() -> None:
    """A second OK HELLO, from a HELLO sent twice, is not taken for the
    reply to the next command."""
    fake = FakeStation()
    link = FakeLink(fake)
    link.push(b"OK HELLO 1 name=Fake fw=0.1 caps= maxlen=16 queue=4")
    ts = TestStation(link)  # its IDLE must still succeed
    assert fake.received[:2] == ["HELLO 1", "IDLE -"]
    ts.close()
