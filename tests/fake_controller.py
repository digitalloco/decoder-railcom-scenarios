"""A scripted controller for offline tests of the runner.

It models a station that sends only what it is given: every cutout
comes from a packet the runner sent, and between sends the station
sends idle packets. The decoder behind it is a script: for each packet
the test expects to be sent, the cutouts each copy of it produces, the
first being the packet's own. A cutout in the script whose packet is
not the one sent is a late reply: the decoder sends it in the cutout
of the next packet to that address, whatever that packet is. `answers`
are the decoder's replies to a packet the script does not cover, in
turn, for the packet each answer names (the speed packet the runner
feeds, as a rule). Nothing is timed; every call returns at once.
"""

from __future__ import annotations

from decoder_railcom.dcc import address_of
from decoder_railcom.drivers.base import ControllerError, Cursor, Cutout

Reply = tuple[bytes, bytes]  # ch1, ch2

IDLE = bytes([0xFF, 0x00])


def cut(packet: bytes, ch1: str = "", ch2: str = "") -> Cutout:
    return Cutout(packet, bytes.fromhex(ch1), bytes.fromhex(ch2), False)


class ScriptedDecoder:
    """The decoder side of both fakes: the cutouts each packet sent
    produces, with late replies held for the next packet to their
    address."""

    def __init__(
        self,
        script: dict[bytes, list[Cutout]],
        answers: list[Cutout] | None = None,
    ) -> None:
        self.script = script
        self.answers = answers or []
        self.late: dict[int, list[Cutout]] = {}
        self._turn = 0

    def copy(self, packet: bytes) -> list[Cutout]:
        """The cutouts of one copy of `packet`."""
        owed = self.late.get(address_of(packet))
        if owed and packet != IDLE:
            # The reply owed from an earlier packet, in this cutout.
            c = owed.pop(0)
            return [Cutout(packet, c.ch1, c.ch2, c.framing_error)]
        scripted = self.script.get(packet)
        if scripted is None:
            return [self._answer(packet)]
        out = []
        for c in scripted:
            if c.packet == packet:
                out.append(c)
            else:
                self.late.setdefault(address_of(c.packet), []).append(c)
        return out

    def _answer(self, packet: bytes) -> Cutout:
        mine = [c for c in self.answers if c.packet == packet]
        if not mine:
            return cut(packet)
        c = mine[self._turn % len(mine)]
        self._turn += 1
        return c


class FakeController:
    def __init__(
        self,
        script: dict[bytes, list[Cutout]],
        answers: list[Cutout] | None = None,
        refuse: set[bytes] | None = None,
    ) -> None:
        self.decoder = ScriptedDecoder(script, answers)
        self.refuse = refuse or set()
        self.stream: list[Cutout] = []
        self.sent: list[tuple[bytes, int]] = []
        self.power_cuts: list[float] = []

    @property
    def script(self) -> dict[bytes, list[Cutout]]:
        return self.decoder.script

    @script.setter
    def script(self, value: dict[bytes, list[Cutout]]) -> None:
        self.decoder.script = value

    def power_cut(self, seconds: float) -> None:
        self.power_cuts.append(seconds)

    def describe(self) -> dict[str, str]:
        return {"driver": "fake"}

    def send(self, packet: bytes, repeat: int) -> None:
        if packet in self.refuse:
            raise ControllerError("refused")
        self.sent.append((packet, repeat))
        # The station's own idle packet while the command reaches it.
        self.stream.append(cut(IDLE))
        for _ in range(repeat):
            self.stream += self.decoder.copy(packet)

    def mark(self) -> Cursor:
        return len(self.stream)

    def cutouts(self, since: Cursor) -> tuple[list[Cutout], Cursor]:
        return self.stream[since:], len(self.stream)

    def lost(self) -> int:
        return 0

    def close(self) -> None:
        pass

    def _is_fed(self) -> list[bool]:
        """For each send, whether the runner's feeder made it: an idle
        packet sent once, or the packet sent once straight after one."""
        out = [False] * len(self.sent)
        for i, (packet, repeat) in enumerate(self.sent):
            if packet == IDLE and repeat == 1 and i + 1 < len(self.sent):
                follower, copies = self.sent[i + 1]
                if follower != IDLE and copies == 1:
                    out[i] = out[i + 1] = True
        return out

    def fed(self) -> list[bytes]:
        """The speed packets the runner sent to fill windows, each after
        an idle packet."""
        flags = self._is_fed()
        return [
            p for (p, _), f in zip(self.sent, flags, strict=True) if f and p != IDLE
        ]

    def own_sends(self) -> list[tuple[bytes, int]]:
        """The sends of the scenario's steps, without the fed pairs."""
        flags = self._is_fed()
        return [s for s, f in zip(self.sent, flags, strict=True) if not f]
