"""Rules every cutout must keep, whatever the step was testing.

The runner checks each cutout in each step's window against these and
reports what it finds apart from the step verdicts (docs/reference/coverage.md,
"Covered: invariant"). They are rules on the form of a reply, not on its
meaning: valid 4/8 codes, channel sizes, the datagram framing and
order of RCN-217 section 3, the bundled 48 bits of RCN-218 4, and
the CRC and reserved bits of the two DCC-A replies that carry a CRC
in one cutout, ShortInfo and ID13.
Each finding names the requirement in docs/reference/coverage.md that it breaks.

A receiver that loses a byte makes a reply look malformed, so a
finding on a cutout with a framing error says so; it is still a
finding, because the checker cannot tell a decoder fault from a
receiver one.
"""

from __future__ import annotations

from dataclasses import dataclass

from decoder_railcom.code import ACK_CODES, NACK_CODE, VALUE, crc8
from decoder_railcom.dcc import hex_text
from decoder_railcom.drivers.base import Cutout
from decoder_railcom.macros import ACCESSORY_CH2_SYMBOLS, VEHICLE_CH2_SYMBOLS

SPECIAL = (*ACK_CODES, NACK_CODE)
RESERVED_CODES = (0xE1, 0xC3, 0x87)  # RCN-217 Table 2

# RCN-217 3.1: the order of identifiers when channel 2 carries several.
VEHICLE_ORDER = (1, 2, 0, 3, 4, 7, 8, 9, 10, 11, 13, 14, 5, 6, 15, 12)
# RCN-217 Table 5: what may stand in channel 1 after a vehicle packet.
VEHICLE_CH1_IDS = (1, 2, 3)
# RCN-217 Table 13: the vehicle DYN subindices the edition assigns; the
# rest are reserved. 24-25, 28-33, 35-45 and 48-63 are the gaps.
VEHICLE_DV_ASSIGNED = frozenset([*range(24), 26, 27, 34, 46, 47])
# RCN-217 Table 6, "command related": channel 2 identifiers that may
# follow only their own command. ID 0 and 8 to 11 are left out, because
# 5.1.1 and 5.6 let their replies come after any later packet (U-05).
XF1_OFF = bytes([0xDD, 0x01])  # RCN-217 5.3.1, the location request


@dataclass(frozen=True)
class Finding:
    rule: str  # requirement id in docs/reference/coverage.md
    detail: str
    # True where the check rests on one reading of a clause the
    # standard leaves open (a U id in docs/reference/coverage.md). An advisory
    # finding is reported but never sets the exit status.
    advisory: bool = False


def packet_kind(packet: bytes) -> str:
    """The RailCom command type of a packet by its first byte
    (RCN-217 Table 4)."""
    if not packet:
        return "other"
    first = packet[0]
    if first == 0:
        return "broadcast"
    if first <= 127 or 192 <= first <= 231:
        return "vehicle"
    if first <= 191:
        return "accessory"
    if first == 254:
        return "dcca"
    if first == 255:
        return "idle"
    return "other"  # 232..252 reserved, 253 XDCC: other specifications


def _codes(ch: bytes, name: str) -> list[Finding]:
    out = []
    for b in ch:
        if b in RESERVED_CODES:
            out.append(Finding("R217-06", f"{name} has reserved code {b:02X}"))
        elif b not in VALUE and b not in SPECIAL:
            out.append(Finding("R217-05", f"{name} has {b:02X}, not a 4/8 code"))
    return out


def _ch1(ch1: bytes) -> list[Finding]:
    """Channel 1 after a vehicle packet: one 12-bit datagram, an
    identifier of Table 5, never ACK or NACK (RCN-217 3)."""
    if not ch1:
        return []
    if any(b in SPECIAL for b in ch1):
        return [Finding("R217-10", f"ch1 {hex_text(ch1)} holds ACK or NACK")]
    if len(ch1) != 2:
        return [Finding("R217-10", f"ch1 {hex_text(ch1)} is not one datagram")]
    ident = VALUE.get(ch1[0], 0) >> 2
    if ident not in VEHICLE_CH1_IDS:
        return [Finding("R217-10", f"ch1 identifier {ident} is not in Table 5")]
    return []


def _ch2(ch2: bytes, lengths: dict[int, int], order: bool) -> list[Finding]:
    """Channel 2: a leading ACK or NACK and nothing but more of them,
    or whole datagrams of the table, in order, then ACK fill."""
    if not ch2:
        return []
    if ch2[0] in SPECIAL:
        if any(b not in SPECIAL for b in ch2):
            return [Finding("R217-12", f"ch2 {hex_text(ch2)}: data after ACK/NACK")]
        return []
    out: list[Finding] = []
    seen: list[int] = []
    i = 0
    while i < len(ch2):
        b = ch2[i]
        if b in SPECIAL:
            # Only ACK may fill the channel after datagrams (RCN-217 3).
            if any(x not in ACK_CODES for x in ch2[i:]):
                out.append(Finding("R217-11", f"ch2 {hex_text(ch2)}: NACK after data"))
            break
        if b not in VALUE:
            break  # already reported as a bad code
        ident = VALUE[b] >> 2
        n = lengths.get(ident)
        if n is None:
            out.append(Finding("R217-20", f"ch2 identifier {ident} is reserved"))
            break
        if i + n > len(ch2) or any(x not in VALUE for x in ch2[i + 1 : i + n]):
            out.append(Finding("R217-11", f"ch2 {hex_text(ch2)}: ID {ident} cut short"))
            break
        seen.append(ident)
        i += n
    if order and seen:
        ranks = [VEHICLE_ORDER.index(x) for x in seen]
        if ranks != sorted(ranks):
            ids = " ".join(str(x) for x in seen)
            out.append(Finding("R217-13", f"ch2 identifiers out of order: {ids}"))
    return out


def _datagrams(ch2: bytes, lengths: dict[int, int]) -> list[tuple[int, int]]:
    """(identifier, index) of each whole datagram in channel 2, stopping
    at the first fault, which _ch2 reports."""
    out = []
    i = 0
    while i < len(ch2):
        b = ch2[i]
        if b in SPECIAL:
            i += 1
            continue
        v = VALUE.get(b)
        n = None if v is None else lengths.get(v >> 2)
        if v is None or n is None or i + n > len(ch2):
            break
        if any(x not in VALUE for x in ch2[i + 1 : i + n]):
            break
        out.append((v >> 2, i))
        i += n
    return out


def _vehicle_ch2_context(c: Cutout) -> list[Finding]:
    """Rules on channel 2 after a vehicle packet that depend on the
    packet before it: a command-related identifier only after its
    command (RCN-217 Table 6), and a DYN subindex the standard assigns
    (Table 13)."""
    out = []
    instruction = c.packet[2:] if c.packet[0] >= 192 else c.packet[1:]
    for ident, i in _datagrams(c.ch2, VEHICLE_CH2_SYMBOLS):
        if ident in (1, 2, 14):
            # The track search reply, only to XF2 off at address 0 (5.2.3).
            out.append(Finding("R217-21", f"ch2 ID {ident} after a vehicle packet"))
        elif ident == 3 and not instruction.startswith(XF1_OFF):
            out.append(Finding("R217-21", "ch2 ID 3 without an XF1 off before it"))
        elif ident == 7:
            sub = VALUE[c.ch2[i + 2]]
            if sub not in VEHICLE_DV_ASSIGNED:
                out.append(Finding("R217-57", f"DYN subindex {sub} is reserved"))
    return out


def _dcca_reply(c: Cutout) -> list[Finding]:
    """CRC and reserved bits of a ShortInfo or ID13 reply.

    Only replies to SELECT and LOGON_ASSIGN are looked at; ID15, the
    reply to LOGON_ENABLE, has no CRC (RCN-218 4.1), and GET_DATA
    replies are a byte stream over several cutouts (4.3). The two are
    told apart by the command sent: SELECT (1101) draws ShortInfo,
    LOGON_ASSIGN (1110) draws ID13. Telling them apart by the reply's
    top bits would assume ShortInfo byte 0 bit 6 is clear, which is
    the open point U-11 itself. The CRC is over bytes
    0 to 4 with start value 0, in byte 5 (5.1 for ShortInfo, format A;
    4 says every reply but ID15 carries one). RCN-218 4.2 does not
    state the ID13 CRC's coverage or start value (U-12), and Annex D
    sets the top bits of the high address byte against 5.1's reserved
    bit 6 (U-11), so those two checks are advisory readings.
    """
    if len(c.packet) < 2 or c.packet[1] >> 4 not in (0xD, 0xE):
        return []  # not SELECT (1101) or LOGON_ASSIGN (1110)
    data = c.ch1 + c.ch2
    if len(data) != 8 or any(b not in VALUE for b in data):
        return []  # silence, ACK/NACK, or a fault reported elsewhere
    n = 0
    for b in data:
        n = (n << 6) | VALUE[b]
    raw = n.to_bytes(6, "big")
    kind = "ShortInfo" if c.packet[1] >> 4 == 0xD else "ID13"
    out = []
    want = crc8(list(raw[:5]))
    if raw[5] != want:
        detail = f"{kind} CRC {raw[5]:02X}, expected {want:02X}"
        if kind == "ID13":
            detail += " (reading of U-12: over bytes 0 to 4, start 0)"
        out.append(Finding("R218-05", detail, advisory=kind == "ID13"))
    if kind == "ShortInfo":
        if raw[0] & 0x40:
            out.append(
                Finding(
                    "R218-21",
                    "ShortInfo byte 0 bit 6 (reserved) is 1 (reading of U-11)",
                    advisory=True,
                )
            )
        if raw[3] & 0x01:
            out.append(Finding("R218-21", "ShortInfo byte 3 bit 0 (reserved) is 1"))
    else:
        # Changeflag F6 is bit 42 of the 48; capability bit 21 of DATA.
        if (n >> 42) & 1:
            out.append(Finding("R218-36", "ID13 changeflag F6 (reserved) is 1"))
        if (n >> 21) & 1:
            out.append(Finding("R218-36", "ID13 capability bit 21 (reserved) is 1"))
    return out


def check(c: Cutout) -> list[Finding]:
    """Every rule that applies to one cutout, given the packet before it."""
    out: list[Finding] = []
    if len(c.ch1) > 2:
        out.append(Finding("R217-04", f"ch1 has {len(c.ch1)} bytes"))
    if len(c.ch2) > 6:
        out.append(Finding("R217-04", f"ch2 has {len(c.ch2)} bytes"))
    out += _codes(c.ch1, "ch1") + _codes(c.ch2, "ch2")
    kind = packet_kind(c.packet)
    if kind == "dcca":
        size = len(c.ch1) + len(c.ch2)
        if size and (len(c.ch1), len(c.ch2)) != (2, 6):
            out.append(
                Finding(
                    "R218-04",
                    f"bundled reply is {len(c.ch1)} + {len(c.ch2)} bytes, not 2 + 6",
                )
            )
        out += _dcca_reply(c)
    elif kind == "vehicle":
        out += _ch1(c.ch1)
        out += _ch2(c.ch2, VEHICLE_CH2_SYMBOLS, order=True)
        out += _vehicle_ch2_context(c)
    elif kind == "accessory":
        # Channel 1 is an SRQ with no identifier (RCN-217 6.1).
        out += _ch2(c.ch2, ACCESSORY_CH2_SYMBOLS, order=False)
    if out and c.framing_error:
        out = [Finding(f.rule, f.detail + " (framing error)") for f in out]
    return out
