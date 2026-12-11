"""Write docs/reference/catalogue.md: every scenario as a readable page, for a
reader who wants to know what is sent and what is expected without
opening the JSON files.

The catalogue is generated from the scenario files, one section per
area, one table per scenario: the step, the packet sent, the reply
expected, the level and the clauses cited with their paraphrase. A
test checks the file in the repository is the generated one.

usage: python -m decoder_railcom.catalogue [scenarios/ docs/reference/catalogue.md]
"""

from __future__ import annotations

import sys
import textwrap
from pathlib import Path

from decoder_railcom.scenario import AREAS, Scenario, Step, load

INTRO = [
    "# Scenario Catalogue",
    "",
    "> **Machine-generated file -- do not edit.** Generated from the",
    "> scenario JSON files under `scenarios/` by",
    "> `python -m decoder_railcom.catalogue` (or `make generated`).",
    "> Edit the scenario files and regenerate.",
    "",
    "Every scenario, step by step: what the step sends, what reply it",
    "expects, how strict the check is and which clause of the standard",
    "it rests on.",
    "",
    "How to read a step. `$A` in a packet is the decoder's address, and",
    "the other `$` names are values the runner fills in or captured",
    "from an earlier step (`reading-a-scenario.md`). The packet",
    "is hex without the XOR byte. The expected reply is a pattern over",
    "the RailCom bytes of channel 1 and channel 2, written with the",
    'macros of `scenario-format.md`; "silent" means no byte in either',
    "channel. The window is how many cutouts to the decoder the reply",
    "may arrive in. A mandatory step gives FAIL on a mismatch, an",
    "advisory step DEVIATION, an optional step ABSENT (`../verdicts.md`).",
    '"always" marks a step that runs even after an earlier step failed,',
    "to put a changed CV back.",
    "",
]


def _sends(st: Step) -> str:
    if st.send is None:
        return "nothing; watches the cutouts that follow"
    out = f"`{st.send.packet}`"
    if st.send.repeat > 1:
        out += f" x{st.send.repeat}"
    if st.power_cut_ms:
        out += f", after {st.power_cut_ms} ms with track power off"
    return out


def _expects(st: Step) -> str:
    e = st.expect
    parts = []
    if e.bundled is not None:
        parts.append(f"both channels `{e.bundled}`")
    if e.ch1:
        parts.append(f"ch1 `{e.ch1}`")
    if e.ch2:
        parts.append(f"ch2 `{e.ch2}`")
    if not parts:
        parts.append("silent")
    if e.match_all:
        parts.append("in every cutout of the window")
    if e.compare is not None:
        c = e.compare
        parts.append(f"and {c['what']} {c['op']} {c['value']}")
    text = ", ".join(parts)
    if st.capture:
        text += f"; captures `{st.capture}`"
    return text


# A pattern longer than this does not fit a line of the PDF as an
# inline code span, so the catalogue shows it as a code block.
LONG_PATTERN = 56


def _patterns(st: Step) -> list[str]:
    e = st.expect
    return [p for p in (e.bundled, e.ch1, e.ch2) if p]


def _expects_tail(st: Step) -> str:
    """What follows a long pattern: channel, window rule, capture."""
    e = st.expect
    which = "both channels" if e.bundled else ("ch1" if e.ch1 else "ch2")
    out = f" ({which})"
    if e.match_all:
        out += ", in every cutout of the window"
    if e.compare is not None:
        c = e.compare
        out += f", and {c['what']} {c['op']} {c['value']}"
    if st.capture:
        out += f"; captures `{st.capture}`"
    return out


def _level(st: Step) -> str:
    out = st.level
    if st.always:
        out += ", always"
    if st.needs:
        out += f", needs `{st.needs}`"
    if st.unless:
        out += f", unless `{st.unless}`"
    if st.uncertainty is not None:
        out += f", reading {st.uncertainty.id}"
    return out


def _cites(st: Step) -> str:
    return "; ".join(f"{c.document.split()[0]} {c.clause}: {c.item}" for c in st.cites)


def scenario_lines(sc: Scenario) -> list[str]:
    tags = [sc.depth, sc.status] + (["slow"] if sc.slow else [])
    lines = [
        f"### `{sc.name}`",
        "",
        *textwrap.wrap(
            f"*{', '.join(tags)}; for {sc.decoder} decoders.* {sc.description}", 72
        ),
        "",
        *textwrap.wrap(f"Assumes: {sc.notes}", 72),
        "",
    ]
    for st in sc.steps:
        head = f"**{st.id}** {st.name}"
        if st.note:
            head += f" ({st.note})"
        lines += textwrap.wrap(head, 72)
        lines += [
            "",
            *_item(f"sends {_sends(st)}; window {st.cutout_window}; {_level(st)}"),
        ]
        long = [pat for pat in _patterns(st) if len(pat) > LONG_PATTERN]
        if long:
            lines += _item("expects the pattern below" + _expects_tail(st))
        else:
            lines += _item(f"expects {_expects(st)}")
        for c in st.cites:
            lines += _item(f"{c.document.split()[0]} {c.clause}: {c.item}")
        for pat in long:
            lines += ["", "  ```text", "  " + pat, "  ```"]
        lines.append("")
    return lines


def _item(text: str) -> list[str]:
    """A list item wrapped to 72 columns with a hanging indent."""
    return textwrap.wrap(text, 72, initial_indent="- ", subsequent_indent="  ")


def build(scenarios: list[Scenario]) -> str:
    """The Markdown of the catalogue for these scenarios."""
    lines = list(INTRO)
    for standard, areas in AREAS.items():
        for area in areas:
            here = sorted(
                (sc for sc in scenarios if sc.standard == standard and sc.area == area),
                key=lambda sc: sc.name,
            )
            if not here:
                continue
            lines += [f"## {standard}/{area}", ""]
            for sc in here:
                lines += scenario_lines(sc)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    folder = Path(args[0]) if args else Path("scenarios")
    out = Path(args[1]) if len(args) > 1 else Path("docs/reference/catalogue.md")
    scenarios = [load(p) for p in sorted(folder.rglob("*.json"))]
    out.write_text(build(scenarios))
    print(f"{out}: {len(scenarios)} scenarios")
    return 0


if __name__ == "__main__":
    sys.exit(main())
