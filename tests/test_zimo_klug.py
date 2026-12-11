"""The ZIMO KLUG driver on a scripted serial port: no device needed."""

from __future__ import annotations

import threading
import time
from pathlib import Path

import pytest

from decoder_railcom.drivers import open_controller
from decoder_railcom.drivers.base import ControllerError, Cutout
from decoder_railcom.drivers.zimo_klug import ZimoKlug
from decoder_railcom.runner import PASS, run_scenario
from decoder_railcom.scenario import RunParams, load

SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios"


class FakePort:
    """A KLUG as the bench saw it: OK to the mode commands, a version
    to PING, and for each senddcc a sendbidi line when `reply` gives
    one for the packet, a buffer-level ack first. Thread-safe, since
    the driver's filler thread and the test both use it."""

    def __init__(self, reply: dict[bytes, str | None]) -> None:
        self.reply = reply
        self.writes: list[str] = []
        self.lines: list[str] = []
        self.lock = threading.Lock()

    def write(self, text: str) -> None:
        with self.lock:
            self.writes.append(text)
            if text in ("RESET", "DCC_EIN"):
                self.lines.append("OK")
            elif text == "PING":
                self.lines.append("KLUG v0.3.6 hB")
            elif text.startswith("senddcc "):
                self.lines.append("senddcc p02")
                packet = bytes.fromhex(text[8:].replace(" ", ""))[:-1]
                line = self.reply.get(packet)
                if line is not None:
                    self.lines.append(line)

    def read_line(self, timeout: float) -> str | None:
        with self.lock:
            if self.lines:
                return self.lines.pop(0)
        time.sleep(min(timeout, 0.001))
        return None

    def close(self) -> None:
        pass

    def sent(self) -> list[str]:
        with self.lock:
            return [w for w in self.writes if w.startswith("senddcc")]


SPEED3 = bytes([3, 0x3F, 0x94])
CV8 = bytes.fromhex("03E40700")
ADR_ACK = "sendbidi s0003 a3 ac 0f 00 00 00 00 00"
POM = "sendbidi s0003 99 a5 a9 b4 00 00 00 00"


def _driver(reply: dict[bytes, str | None]) -> tuple[ZimoKlug, FakePort]:
    port = FakePort(reply)
    ctl = ZimoKlug("/dev/fake", transport=port)
    return ctl, port


@pytest.fixture(autouse=True)
def _fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("decoder_railcom.drivers.zimo_klug.TRACK_UP_S", 0.0)
    monkeypatch.setattr("decoder_railcom.drivers.zimo_klug.LINE_WAIT_S", 0.01)


def test_open_describe_and_close() -> None:
    ctl, port = _driver({})
    assert port.writes[:3] == ["RESET", "PING", "DCC_EIN"]
    assert ctl.describe() == {
        "driver": "zimo-klug",
        "transport": "serial /dev/fake",
        "build": "KLUG v0.3.6 hB",
    }
    ctl.close()
    assert port.writes[-1] == "RESET"


def test_send_adds_the_xor_and_pairs_the_line() -> None:
    ctl, port = _driver({SPEED3: ADR_ACK})
    since = ctl.mark()
    ctl.send(SPEED3, 2)
    assert port.sent() == ["senddcc 03 3f 94 a8"] * 2
    got, cursor = ctl.cutouts(since)
    assert got == [Cutout(SPEED3, b"\xa3\xac", b"\x0f", False)] * 2
    assert cursor == since + 2
    ctl.close()


def test_no_line_is_a_silent_cutout() -> None:
    empty = bytes([99, 0x3F, 0x94])
    ctl, _ = _driver({empty: None})
    since = ctl.mark()
    ctl.send(empty, 1)
    got, _ = ctl.cutouts(since)
    assert got == [Cutout(empty, b"", b"", False)]
    assert got[0].silent
    ctl.close()


def test_pom_value_bytes_and_zero_fillers() -> None:
    ctl, _ = _driver({CV8: POM})
    ctl.send(CV8, 1)
    got, _ = ctl.cutouts(0)
    assert got[-1] == Cutout(CV8, b"\x99\xa5", b"\xa9\xb4", False)
    ctl.close()


def test_too_long_a_packet_is_refused() -> None:
    ctl, _ = _driver({})
    with pytest.raises(ControllerError, match="too long"):
        ctl.send(bytes(18), 1)
    ctl.send(bytes(17), 1)  # 17 bytes plus the XOR is the limit
    ctl.close()


def test_power_cut_sequence() -> None:
    ctl, port = _driver({})
    n = len(port.writes)
    ctl.power_cut(0.0)
    assert port.writes[n : n + 2] == ["RESET", "DCC_EIN"]
    ctl.close()


def test_the_thread_sends_no_speed_packet(monkeypatch: pytest.MonkeyPatch) -> None:
    # Left alone, the driver sends only its keep-alive idle packets:
    # nothing to a vehicle address, and nothing recorded.
    monkeypatch.setattr("decoder_railcom.drivers.zimo_klug.KEEP_ALIVE_S", 0.01)
    ctl, port = _driver({SPEED3: ADR_ACK, CV8: POM})
    since = ctl.mark()
    ctl.send(CV8, 1)
    time.sleep(0.06)
    got, _ = ctl.cutouts(since)
    ctl.close()
    assert [c.packet for c in got] == [CV8]
    sent = port.sent()
    assert sent.count("senddcc 03 e4 07 00 e0") == 1
    assert set(sent) == {"senddcc 03 e4 07 00 e0", "senddcc ff 00 ff"}


def test_an_idle_packet_from_the_runner_is_sent_like_any_other() -> None:
    # The runner's fed pair: its idle packet is sent and recorded, with
    # a silent cutout, and the speed packet after it gets its reply.
    ctl, port = _driver({SPEED3: ADR_ACK})
    since = ctl.mark()
    ctl.send(bytes([0xFF, 0x00]), 1)
    ctl.send(SPEED3, 1)
    got, _ = ctl.cutouts(since)
    ctl.close()
    assert port.sent() == ["senddcc ff 00 ff", "senddcc 03 3f 94 a8"]
    assert got == [
        Cutout(bytes([0xFF, 0x00]), b"", b"", False),
        Cutout(SPEED3, b"\xa3\xac", b"\x0f", False),
    ]


def test_idle_keep_alive(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("decoder_railcom.drivers.zimo_klug.KEEP_ALIVE_S", 0.01)
    ctl, port = _driver({})
    time.sleep(0.06)
    ctl.close()
    assert "senddcc ff 00 ff" in port.sent()
    assert ctl.cutouts(0)[0] == []  # the keep-alive's cutout is not recorded


def test_a_scenario_idle_gets_a_silent_cutout() -> None:
    # idle-silent sends the idle itself and must find it in the stream.
    ctl, _ = _driver({})
    since = ctl.mark()
    ctl.send(bytes([0xFF, 0x00]), 2)
    got, _ = ctl.cutouts(since)
    ctl.close()
    assert got == [Cutout(bytes([0xFF, 0x00]), b"", b"", False)] * 2


def test_speed_dyn_runs_through_the_driver() -> None:
    sc = load(SCENARIOS / "rcn-217" / "channel-2" / "speed-dyn.json")
    # The scenario's speed packet and the fed ones are the profile's
    # $SPD, 3F 95, not SPEED3.
    ctl, _ = _driver({bytes([3, 0x3F, 0x95]): ADR_ACK})
    facts = {"cv28_bit2": False}
    results = run_scenario(ctl, sc, RunParams(3, 0x1234, 0x4321, 0x40), facts)
    ctl.close()
    # The address and an acknowledgement after the speed packet pass;
    # the fake sends no DYN, so the optional step after is not PASS.
    assert results[0].verdict == PASS, results[0].detail
    assert results[1].verdict != PASS


def test_open_controller_knows_the_name() -> None:
    with pytest.raises(ControllerError):
        open_controller("zimo-klug", "/dev/does-not-exist", 0)


def test_late_line_for_another_address_is_not_this_packets_reply() -> None:
    """A sendbidi line whose address is not the sent packet's belongs
    to an earlier packet: it is skipped, and the packet's own line, if
    one follows, is taken; with none, the cutout is silent."""
    from decoder_railcom.drivers.zimo_klug import _address_matches

    broadcast = bytes([0, 0x80])
    ctl, _ = _driver({broadcast: ADR_ACK})  # a late line for address 3
    m = ctl.mark()
    ctl.send(broadcast, 1)
    cuts, _ = ctl.cutouts(m)
    assert [c.silent for c in cuts] == [True]
    ctl.close()
    assert _address_matches("s0003", SPEED3)
    assert not _address_matches("s0003", broadcast)
    assert _address_matches("b0000", broadcast)
    assert _address_matches("l04d2", bytes([0xC4, 0xD2, 0x3F, 0x95]))
    # A long address below 192 is still typed l, with its 14-bit number.
    assert _address_matches("l0080", bytes([0xC0, 0x80, 0x3F, 0x95]))
    assert _address_matches("l0003", bytes([0xC0, 0x03, 0x3F, 0x95]))
    assert not _address_matches("a0080", bytes([0xC0, 0x80, 0x3F, 0x95]))
    assert _address_matches("e00fe", bytes([0xFE, 0xFF, 0x12, 0x34, 0x05]))
    assert _address_matches("a0081", bytes([0x81, 0xF8]))
    assert not _address_matches("s0004", SPEED3)
    assert not _address_matches("zz", SPEED3)
