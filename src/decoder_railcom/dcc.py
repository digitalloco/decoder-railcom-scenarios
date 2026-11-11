"""DCC packet helpers that are standard, not controller: the address a
packet is to, and hex text to bytes."""

from __future__ import annotations


def address_of(packet: bytes) -> int:
    """The address a packet is to, for filtering cutouts: the first
    byte (short loco 1..127, accessory 128..191, 253 XDCC, 254 DCC-A,
    255 idle, 0 broadcast), or the 14-bit long address for 192..231
    (RCN-211 section 3)."""
    if not packet:
        return 255
    first = packet[0]
    if 192 <= first <= 231 and len(packet) > 1:
        return ((first & 0x3F) << 8) | packet[1]
    return first


def address_bytes(packet: bytes) -> bytes:
    """The address bytes a packet starts with: two for a long loco
    address (192..231), otherwise one."""
    if packet and 192 <= packet[0] <= 231:
        return packet[:2]
    return packet[:1]


def _instruction(packet: bytes) -> int | None:
    """Where the instruction byte is in a packet to a loco address,
    short or long, or None for any other packet."""
    if not packet:
        return None
    first = packet[0]
    if 1 <= first <= 127:
        i = 1
    elif 192 <= first <= 231:
        i = 2
    else:
        return None
    return i if len(packet) > i else None


def is_cv_read(packet: bytes) -> bool:
    """A POM or XPOM read to a loco address: instruction 1110-01xx
    (RCN-214 2.4 and 4)."""
    i = _instruction(packet)
    return i is not None and packet[i] & 0xFC == 0xE4


def is_cv_write(packet: bytes) -> bool:
    """A POM or XPOM write to a loco address, bit or byte: instruction
    1110-10xx or 1110-11xx (RCN-214 2.4 and 4)."""
    i = _instruction(packet)
    return i is not None and packet[i] & 0xF8 == 0xE8


def parse_hex(text: str) -> bytes:
    """ "03 E4 07 00" -> bytes; two hex digits per byte, any spacing."""
    parts = text.split()
    for p in parts:
        if len(p) != 2 or any(c not in "0123456789abcdefABCDEF" for c in p):
            raise ValueError(f"not a hex byte: {p!r} in {text!r}")
    return bytes(int(p, 16) for p in parts)


def hex_text(data: bytes) -> str:
    """bytes -> upper-case hex with no spaces, as patterns are matched."""
    return data.hex().upper()
