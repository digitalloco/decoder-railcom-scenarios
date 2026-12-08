"""The local configuration file: the controller and decoder profiles.

A run reads `decoder-railcom.toml` (git-ignored; copy
`decoder-railcom.example.toml`) for what a scenario cannot know: how to
reach the controller, and facts about the decoder under test that
some scenarios need, such as an address with no decoder on it.
Command-line options override the file. TOML is read with the
standard library's tomllib and runs no code, so a third party's file
is data, not a program.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class ConfigError(ValueError):
    pass


# Facts a scenario may require of the decoder in its config,
# with the type each must have. A scenario whose requirement the
# profile does not meet, or does not state, is not run.
FACT_TYPES: dict[str, type] = {
    "cv28_bit2": bool,  # RCN-217 5.2.1: dynamic channel 1 use enabled
    "cv28_bit3": bool,  # RCN-217 5.2.2: ID 3 (Info1) sent in channel 1
    "cv28_bit4": bool,  # RCN-217 5.2.4: logon at long address 0 enabled
}


@dataclass(frozen=True)
class Controller:
    driver: str = "dccex-tcp"
    host: str | None = None
    port: int = 2560
    drive: str = "3:20"  # ADDR:SPEED kept running, or "none"


@dataclass(frozen=True)
class Decoder:
    name: str = "default"
    maker: str = "unknown"
    model: str = "unknown"
    firmware: str = "unknown"
    address: int = 3
    did: str | None = None  # "maker:uid" in hex, as --did
    empty_address: int | None = None  # a vehicle address no decoder has
    long_address: int | None = None  # a free long address, 128..10239
    benign_cv: int | None = None  # a CV that may be written and restored
    missing_cv: int | None = None  # a CV the decoder does not have
    speed: str = "3F 95"  # speed instruction for every speed packet
    # Seconds to wait after a power cut before the step's packet: one
    # decoder sent nothing for 2.2 s after the power came back.
    power_up_s: float = 3.0
    facts: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Retry:
    """A CV read that drew no matching reply is sent again, as `repeat`
    back-to-back copies, up to `max_retries` times. The step's verdict
    stays the one from the scenario's own send (scenario-format.md,
    "Retries")."""

    max_retries: int = 1  # 0 turns retries off
    repeat: int = 3  # copies per retry; one decoder needed three


@dataclass(frozen=True)
class Config:
    controller: Controller
    decoder: Decoder
    path: Path | None
    retry: Retry = Retry()


_CONTROLLER_KEYS = {"driver": str, "host": str, "port": int, "drive": str}
_RETRY_KEYS: dict[str, type] = {"max_retries": int, "repeat": int}
_DECODER_KEYS = {
    "maker": str,
    "model": str,
    "firmware": str,
    "address": int,
    "did": str,
    "empty_address": int,
    "long_address": int,
    "benign_cv": int,
    "missing_cv": int,
    "speed": str,
    "power_up_s": float,
    **FACT_TYPES,
}


def _typed(table: dict[str, Any], keys: dict[str, type], where: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, raw in table.items():
        want = keys.get(k)
        v = raw
        if want is None:
            raise ConfigError(f"{where}: unknown key {k!r}")
        # A whole number is a float too, as TOML writes 3 for 3.0.
        if want is float and isinstance(raw, int) and not isinstance(raw, bool):
            v = float(raw)
        # bool is an int in Python; keep the two apart.
        if not isinstance(v, want) or (want is int and isinstance(v, bool)):
            raise ConfigError(f"{where}.{k}: expected {want.__name__}")
        out[k] = v
    return out


def load(path: Path | None, profile: str | None) -> Config:
    """Read the file and pick a decoder profile. With no file, every
    value is a default; with one profile, it is picked unless named."""
    if path is None:
        if profile is not None:
            raise ConfigError(f"--decoder {profile}: no configuration file")
        return Config(Controller(), Decoder(), None)
    try:
        raw = tomllib.loads(path.read_text())
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise ConfigError(f"{path}: {e}") from e
    unknown = set(raw) - {"controller", "decoder", "retry"}
    if unknown:
        raise ConfigError(f"{path}: unknown table(s) {sorted(unknown)}")
    ctl = Controller(
        **_typed(raw.get("controller", {}), _CONTROLLER_KEYS, "controller")
    )
    retry = Retry(**_typed(raw.get("retry", {}), _RETRY_KEYS, "retry"))
    if not 0 <= retry.max_retries <= 5:
        raise ConfigError("retry.max_retries: must be 0..5")
    if not 1 <= retry.repeat <= 15:
        raise ConfigError("retry.repeat: must be 1..15")
    profiles: dict[str, Any] = raw.get("decoder", {})
    if profile is None:
        if len(profiles) > 1:
            raise ConfigError(
                f"{path}: several decoder profiles, pick one with --decoder: "
                + ", ".join(sorted(profiles))
            )
        profile = next(iter(profiles), None)
    if profile is None:
        return Config(ctl, Decoder(), path, retry)
    if profile not in profiles:
        raise ConfigError(f"{path}: no [decoder.{profile}] profile")
    values = _typed(profiles[profile], _DECODER_KEYS, f"decoder.{profile}")
    facts = {k: values.pop(k) for k in list(values) if k in FACT_TYPES}
    long = values.get("long_address")
    if long is not None and not 128 <= long <= 10239:
        raise ConfigError(f"decoder.{profile}.long_address: must be 128..10239")
    speed = values.get("speed")
    if speed is not None and (
        len(speed.split()) != 2 or speed.split()[0].upper() != "3F"
    ):
        raise ConfigError(
            f"decoder.{profile}.speed: two hex bytes, 3F then the speed byte"
        )
    for key in ("benign_cv", "missing_cv"):
        cv = values.get(key)
        if cv is not None and not 1 <= cv <= 1024:
            raise ConfigError(f"decoder.{profile}.{key}: must be 1..1024")
    return Config(ctl, Decoder(name=profile, facts=facts, **values), path, retry)


def default_path(given: Path | None) -> Path | None:
    """--config if given, else ./decoder-railcom.toml if it exists."""
    if given is not None:
        return given
    local = Path("decoder-railcom.toml")
    return local if local.exists() else None
