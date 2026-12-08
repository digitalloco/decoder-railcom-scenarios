"""The seven expectation macros, expanded to plain regular expressions.

A reply is matched as the upper-case hex string of its bytes on one
channel, so every macro expands to an alternation of two-digit hex
code bytes, wrapped in one non-capturing group so that a quantifier
after a macro repeats the whole of it. Regex quantifiers in braces
({2}, {1,2}) are left alone: a macro always starts with a capital
letter. The format is specified in docs/reference/scenario-format.md, "Macros".
"""

from __future__ import annotations

import re

from decoder_railcom.code import ACK_CODES, CODE, NACK_CODE

_MACRO = re.compile(r"\{([A-Z]+)(?::([^}]*))?\}")
_HEX_BYTE = re.compile(r"[0-9A-Fa-f]{2}")

# Channel 2 datagram lengths in symbols by identifier, for {DG}:
# RCN-217 Table 6 (vehicle) and Table 7 (accessory). An identifier a
# table does not list is reserved and is not a datagram.
VEHICLE_CH2_SYMBOLS: dict[int, int] = {
    0: 2, 1: 2, 2: 2, 3: 3, 4: 6, 7: 3, 8: 6, 9: 6, 10: 6, 11: 6, 12: 6, 13: 6, 14: 2,
}  # fmt: skip
# Accessory ID 3 (STAT4) is 12 bits in 6.4 and in the 26.11.2023 history
# entry; Table 7 still says 36 bits (coverage.md U-03). 6.4 is taken.
ACCESSORY_CH2_SYMBOLS: dict[int, int] = {
    0: 2, 3: 2, 4: 2, 5: 2, 6: 2, 7: 3, 8: 6, 9: 6, 10: 6, 11: 6, 13: 6,
}  # fmt: skip
# Table 7's ID 12 (test feature) has no fixed length and is left out, and
# so is the 12-bit STAT2 of 6.9, which shares ID 8 with the 36-bit XPOM
# reply and is told from it only by length.


class MacroError(ValueError):
    pass


def _hex(b: int) -> str:
    return f"{b:02X}"


def _alt(values: list[int]) -> str:
    """Alternation of the code bytes for some 6-bit values."""
    if len(values) == 1:
        return _hex(CODE[values[0]])
    return "(?:" + "|".join(_hex(CODE[v]) for v in values) + ")"


ANY_CODE = _alt(list(range(64)))
ACK = "(?:" + "|".join(_hex(b) for b in ACK_CODES) + ")"
NACK = _hex(NACK_CODE)


def _int(text: str, low: int, high: int, what: str) -> int:
    if not text.isdigit() or not low <= int(text) <= high:
        raise MacroError(f"{what} must be a decimal {low}..{high}, got {text!r}")
    return int(text)


def sym(ident: int, data: int | None) -> str:
    """A 12-bit datagram, 4-bit id and 8-bit data, as its two symbols.

    The first symbol carries the id and the top two data bits, the
    second the low six. data None means any value.
    """
    if data is None:
        return _alt([(ident << 2) | top for top in range(4)]) + ANY_CODE
    return _alt([(ident << 2) | (data >> 6)]) + _alt([data & 0x3F])


def dyn(sub: int | None) -> str:
    """The 18-bit DYN datagram (RCN-217 5.5): id 7, any 8-bit value, then
    the 6-bit subindex, three symbols. sub None means any subindex."""
    last = ANY_CODE if sub is None else _alt([sub])
    return sym(7, None) + last


def bits(fields: list[tuple[int, int, int]]) -> str:
    """A bundled 48-bit reply (RCN-218 4: eight symbols, channel 1 then
    channel 2, most significant bit first) with the given bit fields
    fixed: each field is (offset from bit 0 at the top, width, value).
    Every symbol becomes the alternation of the 6-bit values that agree
    with every field touching it, so a field may cross symbol
    boundaries and several fields may share a symbol."""
    parts = []
    for k in range(8):
        top = 48 - 6 * k  # the bit above this symbol's highest bit
        mask = want = 0
        for offset, width, value in fields:
            for i in range(width):
                bit = 47 - (offset + i)  # position counted from bit 0
                if top - 6 <= bit < top:
                    mask |= 1 << (bit - (top - 6))
                    if (value >> (width - 1 - i)) & 1:
                        want |= 1 << (bit - (top - 6))
        if mask == 0:
            parts.append(ANY_CODE)
            continue
        parts.append(_alt([v for v in range(64) if v & mask == want]))
    return "".join(parts)


def _bits_fields(arg: str | None) -> list[tuple[int, int, int]]:
    """Parse `offset,width,value[;offset,width,value]...` for {BITS}."""
    fields = []
    for text in (arg or "").split(";"):
        parts = text.split(",")
        if len(parts) != 3:
            raise MacroError(
                f"{{BITS:offset,width,value}} needs three parts, got {text!r}"
            )
        offset = _int(parts[0].strip(), 0, 47, "BITS offset")
        width = _int(parts[1].strip(), 1, 48, "BITS width")
        if offset + width > 48:
            raise MacroError(f"BITS field {text!r} runs past bit 47")
        digits = parts[2].replace(" ", "")
        want = (width + 3) // 4
        if not re.fullmatch(f"[0-9A-Fa-f]{{{want}}}", digits):
            raise MacroError(
                f"BITS value must be {want} hex digits for width {width}, got {parts[2]!r}"
            )
        value = int(digits, 16)
        if value >> width:
            raise MacroError(f"BITS value {parts[2]!r} does not fit in {width} bits")
        fields.append((offset, width, value))
    # Two fields that fix one bit to different values can never match.
    seen: dict[int, int] = {}
    for offset, width, value in fields:
        for i in range(width):
            b = (value >> (width - 1 - i)) & 1
            if seen.setdefault(offset + i, b) != b:
                raise MacroError(f"BITS fields disagree at bit {offset + i}")
    return fields


def datagram(lengths: dict[int, int]) -> str:
    """Any one whole channel 2 datagram, or an ACK or NACK code: each
    identifier followed by as many symbols as its length needs."""
    parts = [ACK, NACK]
    for ident, n in sorted(lengths.items()):
        parts.append(sym(ident, None) + (ANY_CODE * (n - 2) if n > 2 else ""))
    return "(?:" + "|".join(parts) + ")"


def _expand_one(m: re.Match[str], lengths: dict[int, int]) -> str:
    # One group per macro, so a quantifier after it applies to all of it:
    # {NACK}{6} must be six NACKs, not 3 followed by six Cs.
    return "(?:" + _expand_body(m.group(1), m.group(2), lengths) + ")"


def _expand_body(name: str, arg: str | None, lengths: dict[int, int]) -> str:
    if name in ("CODE", "ACK", "NACK", "DG"):
        if arg is not None:
            raise MacroError(f"{{{name}}} takes no argument")
        if name == "DG":
            return datagram(lengths)
        return {"CODE": ANY_CODE, "ACK": ACK, "NACK": NACK}[name]
    if name == "SYM":
        parts = (arg or "").split(",")
        if len(parts) != 2:
            raise MacroError(f"{{SYM:id,data}} needs two arguments, got {arg!r}")
        ident = _int(parts[0].strip(), 0, 15, "SYM id")
        data_text = parts[1].strip()
        if data_text == "*":
            return sym(ident, None)
        if data_text.startswith("!") and _HEX_BYTE.fullmatch(data_text[1:]):
            # Any value but this one: rule it out at the same position.
            return "(?!" + sym(ident, int(data_text[1:], 16)) + ")" + sym(ident, None)
        if not _HEX_BYTE.fullmatch(data_text):
            raise MacroError(
                f"SYM data must be two hex digits, !XX or *, got {data_text!r}"
            )
        return sym(ident, int(data_text, 16))
    if name == "DYN":
        sub_text = (arg or "").strip()
        if sub_text == "*":
            return dyn(None)
        return dyn(_int(sub_text, 0, 63, "DYN subindex"))
    if name == "BITS":
        return bits(_bits_fields(arg))
    raise MacroError(f"unknown macro {{{name}}}")


def expand(pattern: str, decoder: str = "vehicle") -> str:
    """Expand every macro in a pattern; raise MacroError on a bad one.
    `decoder` ("vehicle" or "accessory") picks the table for {DG}."""
    lengths = ACCESSORY_CH2_SYMBOLS if decoder == "accessory" else VEHICLE_CH2_SYMBOLS
    return _MACRO.sub(lambda m: _expand_one(m, lengths), pattern)


def compile_pattern(pattern: str, decoder: str = "vehicle") -> re.Pattern[str]:
    """Expand and compile; the pattern must match a whole channel."""
    try:
        return re.compile(expand(pattern, decoder))
    except re.error as e:
        raise MacroError(f"bad regex after expansion of {pattern!r}: {e}") from e
