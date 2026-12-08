"""A link that plays the station's side of a wire log back.

With `--station replay:<run>/wire.log` (or `--host` for the
decoder-railcom command) the test-station driver talks to a recording
instead of a station, so a run made on someone else's station can be
run again here and a fault in the driver or the runner reproduced.

The replay runs on the recording's clock, not the host's. The
test-station driver notes every clock reading the runner takes and
every `mark` and `cutouts` call it makes, empty ones included, so a
replay holds the run to them in order:

- a clock reading returns the recorded reading;
- a `mark` or `cutouts` call returns what the recorded call did;
- a sleep moves on to the time of the next recorded reading or call;
- a line the driver sends moves on to the time it was recorded, and
  to the station's reply to it.

A station line becomes readable once the replay's time reaches the
time it was recorded, and each step waits until the driver's reader
has taken in every line then due. The runner therefore sees the same
state at every decision as in the recording, takes the same
decisions, and sends the same lines, whatever the threads do.

Each line the driver sends must be the next host line in the
recording, and each call the next recorded call. The first that
differs ends the replay with both sides in the error, which shows
where the driver or the runner now does something else.

A log written before the readings and calls were noted is played back
on its lines alone: the time moves on as the runner sleeps or sends.
That can part from the recording where the runner's own computing
time decided something.
"""

from __future__ import annotations

import re
import threading
import time
from collections import deque
from pathlib import Path

from decoder_railcom.drivers.base import LinkLost
from decoder_railcom.drivers.wire import NOTE, RECEIVED, SENT, escape, read_log

# The driver's notes of its calls (drivers/test_station.py), used when
# the log says every call was noted.
_CALLS_NOTE = "driver test-station: every clock reading, mark and cutouts call is noted"
_CALL = re.compile(
    r"(clock) (-?\d+)|(mark) (\d+)|(cutouts) from (\d+): (\d+), next (\d+)"
)

# The replay clock reads this many seconds at the start of the log, so
# that "long ago" (a time of 0, as for the runner's first refresh) is
# long ago on it too.
START_S = 1000.0
# How long, in real time, a sleep waits for the driver's reader thread
# to take in the lines that became due. Only a fault reaches it.
DRAIN_S = 5.0


class ReplayClock:
    """The recording's clock, as the driver and the runner see it."""

    def __init__(self, link: ReplayLink) -> None:
        self.link = link

    def monotonic(self) -> float:
        """The recorded reading, where every reading was noted; else
        the replay's own time."""
        if self.link.anchored:
            try:
                return START_S + self.link._anchor("clock")[0] / 1e6
            except OSError as e:
                raise LinkLost(str(e)) from e
        with self.link.cond:
            return START_S + self.link.now

    def sleep(self, seconds: float) -> None:
        """Where every reading was noted, the time moves on to the next
        noted reading or call, which is when the recording's sleep
        ended; else by the time slept."""
        if self.link.anchored:
            self.link.to_next_call()
        else:
            self.link.advance(seconds)


class ReplayLink:
    def __init__(self, path: str) -> None:
        self.name = f"replay {path}"
        entries = read_log(Path(path).read_text())
        # (time in seconds, direction, bytes), lines only, in log order.
        self.entries = [
            (us / 1e6, d, data) for us, d, data in entries if d in (SENT, RECEIVED)
        ]
        if not any(d == SENT for _, d, _ in self.entries):
            raise OSError(f"{path}: no host lines; not a wire log")
        # The driver's calls in order, as (time, kind, numbers), when
        # every call was noted; a log without that is replayed on the
        # lines alone.
        notes = [(us / 1e6, data.decode()) for us, d, data in entries if d == NOTE]
        self.calls: deque[tuple[float, str, list[int]]] = deque()
        self.anchored = any(text == _CALLS_NOTE for _, text in notes)
        if self.anchored:
            for at, text in notes:
                m = _CALL.fullmatch(text)
                if m is not None:
                    kind = m.group(1) or m.group(3) or m.group(5)
                    nums = [
                        int(g)
                        for g in m.groups()
                        if g is not None and g.lstrip("-").isdigit()
                    ]
                    self.calls.append((at, kind, nums))
            self.anchor = self._anchor
        self.pos = 0  # the next entry not yet released or matched
        self.now = 0.0  # the replay's time on the recording's scale
        self.ready: deque[bytes] = deque()
        self.idle = False  # the reader has taken every released line
        self.ended: str | None = None
        self.cond = threading.Condition()
        self.clock = ReplayClock(self)

    def _release(self) -> None:
        """Make readable every station line due by now, up to the next
        host line, which only the driver's own write can pass."""
        while self.pos < len(self.entries):
            at, direction, data = self.entries[self.pos]
            if direction != RECEIVED or at > self.now:
                break
            self.ready.append(data)
            self.pos += 1
        if self.ready:
            self.idle = False
        self.cond.notify_all()

    def _end(self, why: str) -> None:
        self.ended = why
        self.cond.notify_all()

    def write(self, data: bytes) -> None:
        line = data.rstrip(b"\r\n")
        with self.cond:
            if self.ended is not None:
                return
            # The station lines recorded before this host line had all
            # arrived when it was sent.
            host = self._next_host()
            if host == len(self.entries):
                self._end(f"replay: sent {escape(line)!r} after the end")
                return
            at, _, want = self.entries[host]
            if line != want:
                n = sum(1 for _, d, _ in self.entries[: host + 1] if d == SENT)
                self._end(
                    f"replay: sent {escape(line)!r}, recording has"
                    f" {escape(want)!r} (host line {n})"
                )
                return
            self.ready.extend(data for _, _, data in self.entries[self.pos : host])
            self.pos = host + 1
            self.now = max(self.now, at)
            # Every command has one reply; the driver waits for it, so
            # the time moves on to when it came.
            for reply_at, direction, text in self.entries[self.pos :]:
                if direction == SENT:
                    break
                if text.startswith((b"OK", b"ERR")):
                    self.now = max(self.now, reply_at)
                    break
            self._release()

    def _anchor(self, kind: str) -> list[int]:
        """The driver's next call, `mark` or `cutouts`: the time moves
        to when the recording made it, the lines due by then are taken
        in, and the numbers it noted are returned for the driver to
        match. Raises OSError where the replay parts from the record."""
        with self.cond:
            if self.ended is None:
                if not self.calls:
                    self._end(f"replay: a {kind} call after the recording's last")
                else:
                    at, recorded, nums = self.calls.popleft()
                    i = self._next_host()
                    host = self.entries[i] if i < len(self.entries) else None
                    if recorded != kind:
                        self._end(f"replay: a {kind} call, recording has {recorded}")
                    elif host is not None and host[0] < at:
                        self._end(
                            f"replay: a {kind} call, recording sent"
                            f" {escape(host[2])!r} first"
                        )
                    else:
                        self.now = max(self.now, at)
                        self._release()
                        self._drain()
                        return nums
            raise OSError(self.ended)

    def to_next_call(self) -> None:
        """Move the time on to the next noted call, and wait until the
        reader has taken in every line due by then."""
        with self.cond:
            if self.calls:
                self.now = max(self.now, self.calls[0][0])
            self._release()
            self._drain()

    def advance(self, seconds: float) -> None:
        """Move the time on and wait until the reader has taken in
        every line that became due."""
        with self.cond:
            self.now += seconds
            self._release()
            self._drain()

    def _drain(self) -> None:
        """With the lock held: wait until the reader has taken in every
        released line."""
        end = time.monotonic() + DRAIN_S
        while not (self.idle or self.ended):
            left = end - time.monotonic()
            if left <= 0:
                break
            self.cond.wait(left)

    def _next_host(self) -> int:
        """The index of the next host line not yet matched, or the end."""
        i = self.pos
        while i < len(self.entries) and self.entries[i][1] != SENT:
            i += 1
        return i

    def read_line(self, timeout: float) -> bytes | None:
        end = time.monotonic() + timeout
        with self.cond:
            while not self.ready:
                if self.ended is not None:
                    raise OSError(self.ended)
                # Back here with nothing left: every line given out has
                # been dealt with by the reader.
                self.idle = True
                self.cond.notify_all()
                left = end - time.monotonic()
                if left <= 0:
                    return None
                self.cond.wait(left)
            return self.ready.popleft()

    def close(self) -> None:
        pass
