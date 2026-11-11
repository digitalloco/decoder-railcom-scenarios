"""Command station drivers, one module each; see docs/controllers.md."""

from __future__ import annotations

from decoder_railcom.drivers.base import Controller, ControllerError, Cursor, Cutout

DRIVERS = ("dccex-tcp", "zimo-klug")


def open_controller(
    name: str, host: str, port: int, drive: tuple[int, int] | None
) -> Controller:
    if name == "dccex-tcp":
        from decoder_railcom.drivers.dccex_tcp import DccexTcp

        return DccexTcp(host, port, drive)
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
    "open_controller",
]
