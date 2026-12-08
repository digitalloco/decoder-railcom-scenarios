"""Command station drivers, one module each; see docs/reference/controllers.md."""

from __future__ import annotations

import socket

from decoder_railcom.drivers.base import (
    Controller,
    ControllerError,
    Cursor,
    Cutout,
    LinkLost,
)
from decoder_railcom.drivers.wire import WireLog

DRIVERS = ("dccex-tcp", "test-station", "zimo-klug")


def _unreachable(host: str, port: int, e: OSError) -> str:
    """Why a station could not be opened, in plain words; the operating
    system's own text differs from one system to the next."""
    if host.startswith("replay:"):
        return f"cannot read the wire log {host.removeprefix('replay:')}: {e}"
    where = f"{host}:{port}"
    if isinstance(e, ConnectionRefusedError):
        return f"cannot reach {where}: nothing is listening on that port"
    if isinstance(e, socket.gaierror):
        return f"cannot reach {where}: the host name was not found"
    if isinstance(e, TimeoutError):
        return f"cannot reach {where}: no answer to the connection"
    return f"cannot reach {where}: {e}"


def open_controller(
    name: str,
    host: str,
    port: int,
    drive: tuple[int, int] | None,
    wire: WireLog | None = None,
) -> Controller:
    """`wire` receives every line to and from the station; the KLUG
    driver does not write one."""
    if name == "dccex-tcp":
        from decoder_railcom.drivers.dccex_tcp import DccexTcp

        try:
            return DccexTcp(host, port, drive, wire)
        except OSError as e:
            raise ControllerError(_unreachable(host, port, e)) from e
    if name == "test-station":
        from decoder_railcom.drivers import test_station as ts

        try:
            link = ts.open_link(host, port)
        except OSError as e:
            raise ControllerError(_unreachable(host, port, e)) from e
        return ts.TestStation(link, drive, wire)
    if name == "zimo-klug":
        # `host` is the serial device path; the port number is unused.
        from decoder_railcom.drivers.zimo_klug import ZimoKlug

        try:
            return ZimoKlug(host, drive)
        except OSError as e:
            raise ControllerError(f"cannot open {host}: {e}") from e
    raise ControllerError(f"unknown controller {name!r}; one of {DRIVERS}")


__all__ = [
    "DRIVERS",
    "Controller",
    "ControllerError",
    "Cursor",
    "Cutout",
    "LinkLost",
    "WireLog",
    "open_controller",
]
