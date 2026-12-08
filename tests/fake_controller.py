"""A scripted controller for offline tests of the runner.

It emits cutouts from a script: for each packet the test expects to be
sent, the cutouts each copy of it produces (the first being the
packet's own, where a direct reply would be).
Between sends it emits background cutouts after a refresh packet, as
a real station does for a running loco. Nothing is timed; every call
returns at once.
"""

from __future__ import annotations

from decoder_railcom.drivers.base import ControllerError, Cursor, Cutout

Reply = tuple[bytes, bytes]  # ch1, ch2


def cut(packet: bytes, ch1: str = "", ch2: str = "") -> Cutout:
    return Cutout(packet, bytes.fromhex(ch1), bytes.fromhex(ch2), False)


class FakeController:
    def __init__(
        self,
        script: dict[bytes, list[Cutout]],
        background: list[Cutout] | None = None,
        refuse: set[bytes] | None = None,
    ) -> None:
        self.script = script
        self.background = background or []
        self.refuse = refuse or set()
        self.stream: list[Cutout] = []
        self.sent: list[tuple[bytes, int]] = []
        self.power_cuts: list[float] = []
        self._bg = 0

    def _tick(self, n: int) -> None:
        for _ in range(n):
            if self.background:
                self.stream.append(self.background[self._bg % len(self.background)])
                self._bg += 1

    def power_cut(self, seconds: float) -> None:
        self.power_cuts.append(seconds)

    def describe(self) -> dict[str, str]:
        return {"driver": "fake"}

    def send(self, packet: bytes, repeat: int) -> None:
        if packet in self.refuse:
            raise ControllerError("refused")
        self.sent.append((packet, repeat))
        self._tick(3)  # a real station takes a while to send
        for _ in range(repeat):
            self.stream += self.script.get(packet, [cut(packet)])
        self._tick(12)

    def mark(self) -> Cursor:
        return len(self.stream)

    def cutouts(self, since: Cursor) -> tuple[list[Cutout], Cursor]:
        self._tick(2)
        return self.stream[since:], len(self.stream)

    def lost(self) -> int:
        return 0

    def close(self) -> None:
        pass
