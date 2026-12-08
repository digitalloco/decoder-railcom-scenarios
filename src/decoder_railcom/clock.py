"""The clock the runner reads and sleeps on.

On a station the clock is the host's own. When a recorded run is
played back (drivers/replay.py), the clock is the recording's: time
passes only as the runner sleeps or sends, and the station's lines
come in at the times they were recorded. Every decision the runner
takes on time (a refresh due, a deadline passed, the 0.5 s reply
limit) is then taken at the same point as in the recording, so the
replay sends the same lines.

A driver that runs on another clock says so with a `clock`
attribute; `clock_of` gives the controller's clock, or the host's.
"""

from __future__ import annotations

import time
from typing import Protocol


class Clock(Protocol):
    def monotonic(self) -> float:
        """Seconds, from an arbitrary start; only differences count."""
        ...

    def sleep(self, seconds: float) -> None: ...


class HostClock:
    def monotonic(self) -> float:
        return time.monotonic()

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)


HOST = HostClock()


def clock_of(controller: object) -> Clock:
    """The controller's own clock, if it has one, or the host's."""
    clock = getattr(controller, "clock", None)
    return clock if clock is not None else HOST
