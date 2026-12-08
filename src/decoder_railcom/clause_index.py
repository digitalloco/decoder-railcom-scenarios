"""Write docs/reference/clause-index.md: every clause the scenarios cite, by
standard, with the scenarios that cite it.

The index is generated from the scenario files, so a reader who
starts from a clause of a standard finds the scenarios for it, and a
clause no scenario cites is simply not there (docs/reference/coverage.md holds
the requirement table, including the gaps). A test checks the file
in the repository is the generated one.

usage: python -m decoder_railcom.clause_index [scenarios/ docs/reference/clause-index.md]
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

from decoder_railcom.scenario import Scenario, load

# A clause sorts by its numeric parts, so 5.1.10 comes after 5.1.2 and
# "Table 6" or "Annex D" after the numbered clauses.
_NUMBER = re.compile(r"\d+")


def clause_key(clause: str) -> tuple[int, tuple[int, ...], str]:
    """A sort key: numbered clauses first, in numeric order."""
    head = clause.split(",")[0].split()[0] if clause.strip() else ""
    numbered = bool(head) and head[0].isdigit()
    numbers = tuple(int(n) for n in _NUMBER.findall(clause))
    return (0 if numbered else 1, numbers, clause)


def build(scenarios: list[Scenario]) -> str:
    """The Markdown of the index for these scenarios."""
    # document -> clause -> scenario name -> number of citing steps
    cites: dict[str, dict[str, dict[str, int]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(int))
    )
    for sc in scenarios:
        for st in sc.steps:
            for c in st.cites:
                cites[c.document][c.clause][sc.name] += 1
    lines = [
        "# Clause Index",
        "",
        "> **Machine-generated file -- do not edit.** Generated from the",
        "> scenario JSON files under `scenarios/` by",
        "> `python -m decoder_railcom.clause_index` (or `make generated`).",
        "> Edit the scenario files and regenerate.",
        "",
        "Every clause the scenarios cite, by standard, with the scenarios",
        "that cite it. A number in brackets is how many steps of the",
        "scenario cite the clause. The requirement table with the gaps is",
        "`coverage.md`.",
        "",
    ]
    for document in sorted(cites):
        lines += [
            f"## {document}",
            "",
            "| Clause | Scenarios |",
            "| ------ | ------------------------------------------ |",
        ]
        for clause in sorted(cites[document], key=clause_key):
            names = cites[document][clause]
            cell = ", ".join(
                f"`{name}`" + (f" ({n})" if n > 1 else "")
                for name, n in sorted(names.items())
            )
            lines.append(f"| {clause} | {cell} |")
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    folder = Path(args[0]) if args else Path("scenarios")
    out = Path(args[1]) if len(args) > 1 else Path("docs/reference/clause-index.md")
    scenarios = [load(p) for p in sorted(folder.rglob("*.json"))]
    out.write_text(build(scenarios))
    print(f"{out}: {len(scenarios)} scenarios")
    return 0


if __name__ == "__main__":
    sys.exit(main())
