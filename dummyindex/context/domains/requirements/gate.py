"""Warn-only gate for the required-setup manifest: decides one ``UserPromptSubmit``.

Never blocks. Every prompt passes. Unmet rows (missing, version-mismatch) and
internal errors only produce a warning, shown to the user (``systemMessage``) and
given to the model (``additionalContext``). An ``unknown`` row proves no gap, so it
stays silent, as in ``requirements check``.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dummyindex.context.shared.atomic_io import write_text_atomic

from .check import CLI_FIX, SYNC_FIX, UNMET_STATUSES, check_requirements
from .constants import BYPASS_ENV, BYPASS_REL, CONFIG_TOML_REL, OK_MARKER_REL
from .enums import RequirementStatus
from .errors import RequirementsError
from .models import RequirementRow
from .toml_io import read_requirements

_PASS_PREFIXES = ("/dummyindex", "/plugin", "/clear", "/exit")
_MAX_BYPASS_HOURS = 24
_MUTE_HINT = (
    f"Mute this warning: `dummyindex context requirements bypass --hours N` (1-24), "
    f"or set {BYPASS_ENV}=1."
)


@dataclass(frozen=True)
class GateDecision:
    """``warning`` is ``None`` when the prompt needs no message."""

    warning: str | None


def gate_decision(
    rows: tuple[RequirementRow, ...], *, prompt: str, bypass: bool
) -> GateDecision:
    if bypass or prompt.lstrip().startswith(_PASS_PREFIXES):
        return GateDecision(warning=None)
    unmet = [row for row in rows if row.status in UNMET_STATUSES]
    return GateDecision(warning=_unmet_warning(unmet) if unmet else None)


def read_bypass(project_root: Path, *, env: Mapping[str, str], now: datetime) -> bool:
    """True when the env var is ``1`` or a non-expired bypass file exists."""
    if env.get(BYPASS_ENV) == "1":
        return True
    try:
        data = json.loads((project_root / BYPASS_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(data, dict):
        return False
    expires = _parse_utc(data.get("expires"))
    return expires is not None and expires > now


def write_bypass(project_root: Path, hours: int, *, now: datetime) -> Path:
    if isinstance(hours, bool) or not isinstance(hours, int):
        raise ValueError("bypass hours must be an integer")
    if not 1 <= hours <= _MAX_BYPASS_HOURS:
        raise ValueError(f"bypass hours must be 1-{_MAX_BYPASS_HOURS}, got {hours}")
    path = project_root / BYPASS_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    expires = now.astimezone(timezone.utc) + timedelta(hours=hours)
    write_text_atomic(path, json.dumps({"expires": expires.isoformat()}) + "\n")
    return path


def write_ok_marker(project_root: Path, cli_version: str) -> None:
    """The hook's fast path trusts this marker only for the CLI version it names."""
    path = project_root / OK_MARKER_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    write_text_atomic(path, f"ok {cli_version}\n")


def run_gate(
    project_root: Path,
    stdin_text: str,
    *,
    claude_config_dir: Path,
    family_stamp: str | None,
    cli_version: str,
    env: Mapping[str, str],
    now: datetime | None = None,
) -> str:
    """Hook output for one prompt: warning JSON or ``""``. Never a block."""
    config = project_root / CONFIG_TOML_REL
    if not config.exists():
        return ""
    moment = now or datetime.now(timezone.utc)
    try:
        requirements = read_requirements(config)
        if requirements is None:
            return ""
        rows = check_requirements(
            project_root,
            requirements,
            claude_config_dir=claude_config_dir,
            family_stamp=family_stamp,
            cli_version=cli_version,
        )
        if all(row.status is RequirementStatus.SATISFIED for row in rows):
            try:
                write_ok_marker(project_root, cli_version)
            except OSError:
                # Read-only cache is not a setup gap; the marker is only a fast path.
                pass
            return ""
        decision = gate_decision(
            rows,
            prompt=_prompt_from(stdin_text),
            bypass=read_bypass(project_root, env=env, now=moment),
        )
    except RequirementsError as exc:
        return _context_json(f"requirements check skipped, config.toml invalid: {exc}")
    except Exception as exc:  # noqa: BLE001
        # Fail-open is the contract: any internal error passes the prompt with a warning.
        return _context_json(f"requirements gate error, prompt passed: {exc}")
    if decision.warning:
        return _context_json(decision.warning, to_user=True)
    return ""


def _prompt_from(stdin_text: str) -> str:
    try:
        data = json.loads(stdin_text)
    except ValueError:
        return ""
    prompt = data.get("prompt") if isinstance(data, dict) else None
    return prompt if isinstance(prompt, str) else ""


def _parse_utc(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def _unmet_warning(rows: list[RequirementRow]) -> str:
    lines = [
        "Required dummyindex setup is not met (.context/config.toml). Prompt passed:"
    ]
    for row in rows:
        fix = row.fix or SYNC_FIX
        detail = f": {row.reason}" if row.reason else ""
        lines.append(
            f"- {row.kind.value} {row.name} is {row.status.value}{detail}. Fix: {fix}"
        )
    lines.append(
        f"Run `{SYNC_FIX}` in another terminal. "
        f"If the CLI is outdated, install it: {CLI_FIX}."
    )
    lines.append(_MUTE_HINT)
    return "\n".join(lines)


def _context_json(text: str, *, to_user: bool = False) -> str:
    out: dict[str, object] = {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": text,
        }
    }
    if to_user:
        out["systemMessage"] = text
    return json.dumps(out)
