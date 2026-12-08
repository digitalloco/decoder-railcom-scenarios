"""The controller interface: what a command station driver provides.

A driver puts DCC packets on the rails and hands back the stream of
RailCom cutouts, nothing more. Matching a reply to its request needs
the DCC address rules and a packet comparison, which are standard,
not controller, so the core does that and every driver is the same
thin thing. docs/reference/controllers.md says what a driver must guarantee.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

# Opaque to the core: a ring sequence number, a stream index, whatever
# lets the driver continue from where the last read stopped.
Cursor = int


@dataclass(frozen=True)
class Cutout:
    """One RailCom cutout: the DCC packet before it (without the XOR
    byte) and the bytes heard on each channel, empty for none."""

    packet: bytes
    ch1: bytes
    ch2: bytes
    framing_error: bool

    @property
    def silent(self) -> bool:
        return not self.ch1 and not self.ch2


class ControllerError(Exception):
    """The controller refused or could not do what was asked."""


class LinkLost(ControllerError):
    """The link to the station is gone, or a replay has parted from its
    recording: nothing more can be sent, so the run stops."""


class Controller(Protocol):
    def describe(self) -> dict[str, str]:
        """What the results file records: firmware, build, transport."""
        ...

    def send(self, packet: bytes, repeat: int) -> None:
        """Put the packet (without XOR) on the rails `repeat` times.
        Raises ControllerError if the controller refuses it."""
        ...

    def mark(self) -> Cursor:
        """A cursor at the next cutout to happen."""
        ...

    def cutouts(self, since: Cursor) -> tuple[list[Cutout], Cursor]:
        """Every cutout from the cursor, any address, silent ones
        included, oldest first, and the cursor to continue from. May
        return an empty list when nothing has happened yet."""
        ...

    def lost(self) -> int:
        """Cutout records the station has reported lost so far, as a
        gap in its sequence numbers; 0 from a driver that cannot tell.
        The runner makes a step during which this rises an ERROR."""
        ...

    def power_cut(self, seconds: float) -> None:
        """Take the track power off for `seconds` and put it back, with
        RailCom still on, ready for the next send."""
        ...

    def close(self) -> None:
        """Leave the bench as the driver's options say."""
        ...
