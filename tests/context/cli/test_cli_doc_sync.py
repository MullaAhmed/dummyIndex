"""Doc-sync guards: every ContextSubcommand must be documented everywhere.

Help and doc surfaces have silently lagged new subcommands. Guarded surfaces:
- ``dummyindex context --help``, via ``dispatch(["--help"])`` so wrapping counts.
- ``docs/guide/07-cli.md``, the public CLI guide ("every command").
- ``dummyindex --help``, whose lazy enum import must render every name rather
  than silently fall through to its except-branch.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from dummyindex.context.domains.equip import SCHEMA_VERSION
from dummyindex.context.domains.equip.enums import EquipVerb
from dummyindex.context.domains.memory.enums import MemoryVerb
from dummyindex.context.enums import ContextSubcommand, RequirementsVerb
from tests.paths import REPO_ROOT

_REPO_ROOT = REPO_ROOT
_COMMAND_REFERENCE = _REPO_ROOT / "docs" / "COMMANDS.md"
_CLI_GUIDE = _REPO_ROOT / "docs" / "guide" / "07-cli.md"
_SHIPPED_SKILL = _REPO_ROOT / "dummyindex" / "skills" / "skill.md"
_DEFAULT_PLUGIN_DOCS = (
    _COMMAND_REFERENCE,
    _CLI_GUIDE,
    _SHIPPED_SKILL,
)
# Shared with the sibling canary module (`test_cli_doc_sync_policy_canary.py`)
# so both files parametrize the same three docs under the same ids from one
# tuple instead of two independently hand-kept copies.
_DOC_IDS = ("command-reference", "cli-guide", "shipped-skill")

# The build verb surface that must stay documented (these drift WITHIN the
# `build` subcommand, below name granularity, so they need their own guard).
_BUILD_VERBS = ("--next", "--next-wave", "--check", "--skip", "--status")


@pytest.mark.unit
def test_usage_documents_every_subcommand(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Each subcommand starts its own usage line in `context --help`."""
    from dummyindex.context.cli import dispatch

    assert dispatch(["--help"]) == 0
    out = capsys.readouterr().out
    missing = [
        sub.value
        for sub in ContextSubcommand
        if not re.search(rf"^\s*{re.escape(sub.value)}\b", out, re.MULTILINE)
    ]
    assert not missing, f"`dummyindex context --help` has no usage line for: {missing}"


@pytest.mark.unit
@pytest.mark.parametrize("verb", list(MemoryVerb), ids=lambda verb: verb.value)
def test_usage_documents_every_memory_verb(
    verb: MemoryVerb,
) -> None:
    """Every wire-only memory verb remains visible in context help."""
    usage = _context_usage()
    assert verb.value in usage, (
        f"`dummyindex context --help` memory block omits {verb.value!r}"
    )


@pytest.mark.unit
def test_cli_guide_documents_every_subcommand() -> None:
    """docs/guide/07-cli.md names every subcommand as a documented command.

    A bare-substring check is deliberately not enough: `preflight` once
    appeared in prose while having no section. Require the full
    `dummyindex context <sub>` command form (the guide's heading style).
    """
    assert _CLI_GUIDE.is_file(), f"CLI guide not found at {_CLI_GUIDE}"
    text = _CLI_GUIDE.read_text(encoding="utf-8")
    missing = [
        sub.value
        for sub in ContextSubcommand
        if f"dummyindex context {sub.value}" not in text
    ]
    assert not missing, f"docs/guide/07-cli.md does not document: {missing}"


@pytest.mark.unit
@pytest.mark.parametrize("verb", list(RequirementsVerb), ids=lambda verb: verb.value)
def test_requirements_verb_documented_in_help_and_docs(verb: RequirementsVerb) -> None:
    """Each requirements verb appears in its own help block and both docs."""
    from dummyindex.context.cli.help import usage_for

    command = f"dummyindex context requirements {verb.value}"
    assert command in _CLI_GUIDE.read_text(encoding="utf-8")
    assert command in _COMMAND_REFERENCE.read_text(encoding="utf-8")
    usage = usage_for(ContextSubcommand.REQUIREMENTS)
    assert re.search(rf"\b{re.escape(verb.value)}\b", usage), (
        f"`context requirements --help` omits {verb.value!r}"
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    "command",
    [
        "dummyindex context upgrade --if-stale",
        "dummyindex context gc delete --kind equipment",
        "dummyindex context gc delete --kind council",
    ],
    ids=["upgrade-if-stale", "gc-delete-equipment", "gc-delete-council"],
)
def test_upgrade_and_equipment_delete_documented_in_help_and_docs(command: str) -> None:
    """`upgrade --if-stale` and the `gc delete` kinds appear in help and both docs."""
    from dummyindex.context.cli.help import usage_for

    assert command in _CLI_GUIDE.read_text(encoding="utf-8")
    assert command in _COMMAND_REFERENCE.read_text(encoding="utf-8")
    sub = ContextSubcommand.UPGRADE if "upgrade" in command else ContextSubcommand.GC
    flags = command.split(f"context {sub.value} ", 1)[1]
    assert flags.split()[0] in usage_for(sub), (
        f"`context {sub.value} --help` omits {flags.split()[0]!r}"
    )


@pytest.mark.unit
def test_top_level_help_lists_every_subcommand(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """`dummyindex --help` renders every subcommand via its enum-derived list."""
    from dummyindex.__main__ import _print_help

    _print_help()
    out = capsys.readouterr().out
    missing = [sub.value for sub in ContextSubcommand if sub.value not in out]
    assert not missing, f"top-level --help output is missing: {missing}"


@pytest.mark.unit
def test_top_level_help_labels_default_plugin_opt_out_alias(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The canonical spelling leads; the old spelling remains labeled."""
    from dummyindex.__main__ import _print_help

    _print_help()
    out = " ".join(capsys.readouterr().out.split())
    assert "[--no-default-plugins] [--no-superpowers]" in out
    assert (
        "--no-default-plugins skip all default Claude plugins for this run; "
        "--no-superpowers is a compatibility alias."
    ) in out
    assert out.index("--no-default-plugins") < out.index("--no-superpowers")


@pytest.mark.unit
@pytest.mark.parametrize(
    "doc_path",
    _DEFAULT_PLUGIN_DOCS,
    ids=_DOC_IDS,
)
def test_default_plugin_docs_pin_targets_and_reviewed_trust(
    doc_path: Path,
) -> None:
    """Every shipped long-form surface pins identity and reviewed blast radius."""
    text = doc_path.read_text(encoding="utf-8")
    flat = " ".join(text.split())

    required_tokens = (
        "superpowers@claude-plugins-official",
        "caveman@caveman",
        "JuliusBrussee/caveman",
        "i-have-adhd@i-have-adhd",
        "ayghri/i-have-adhd",
        "tracks the latest upstream default branch",
        "never a commit SHA",
        "SessionStart",
        "UserPromptSubmit",
        "Node command hook",
        "runs_code=true",
        "opt-in `SessionStart` shell command hook",
        "per-profile `.i-have-adhd-always` flag",
        "ponytail@ponytail",
        "DietrichGebert/ponytail",
        "SubagentStart",
    )
    missing = [token for token in required_tokens if token not in flat]
    assert not missing, f"{doc_path.relative_to(_REPO_ROOT)} omits: {missing}"
    assert re.search(r"narrow,? reviewed built-in exception", flat)
    assert "equip" in flat
    assert "approval" in flat


@pytest.mark.unit
@pytest.mark.parametrize(
    "doc_path",
    _DEFAULT_PLUGIN_DOCS,
    ids=_DOC_IDS,
)
def test_default_plugin_docs_pin_host_scope_and_opt_out_layers(
    doc_path: Path,
) -> None:
    """Host boundaries and the three opt-out scopes cannot drift independently."""
    text = doc_path.read_text(encoding="utf-8")
    flat = " ".join(text.split())

    for token in (
        "--no-default-plugins",
        "--no-superpowers",
        "Codex-only",
        ".claude/**",
        "Claude runner",
        "managed project",
        "global guidance",
        "default_plugins_enabled",
        "enabledPlugins",
        "tombstone",
    ):
        assert token in flat, f"{doc_path.relative_to(_REPO_ROOT)} omits {token!r}"

    assert re.search(
        r"(?i)(?:a )?malformed (?:`.context/config.json`|config) fails closed",
        flat,
    )
    assert re.search(r"(?i)claude.{0,20}`both`", flat)
    assert re.search(r"(?i)one[- ]run.{0,20}all", flat)
    assert re.search(r"(?i)durable.{0,20}all", flat)
    assert re.search(
        r"`default_plugins_enabled`.{0,20}`false`|"
        r"`default_plugins_enabled: false`",
        flat,
    )
    assert re.search(
        r"`enabledPlugins`.{0,80}`false`|`false`.{0,80}`enabledPlugins`", flat
    )
    assert re.search(r"(?i)compatibility alias|legacy", flat)
    assert re.search(
        r"(?i)do not persist|without persisting|neither flag persists", flat
    )


# --- verb/flag-granularity guards
#
# Name-granularity guards miss drift WITHIN a subcommand (verbs, flags, an
# embedded `(v2)` literal lagging SCHEMA_VERSION); these catch that finer class.


def _context_usage() -> str:
    import contextlib
    import io

    from dummyindex.context.cli import dispatch

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert dispatch(["--help"]) == 0
    return buf.getvalue()


@pytest.mark.unit
@pytest.mark.parametrize("verb", list(EquipVerb), ids=lambda v: v.value)
def test_usage_documents_every_equip_verb(verb: EquipVerb) -> None:
    """`context --help` AND the guide name every `equip <verb>`."""
    usage = _context_usage()
    pat = rf"equip {re.escape(verb.value)}\b"
    assert re.search(pat, usage), f"`context --help` has no `equip {verb.value}` line"
    guide = _CLI_GUIDE.read_text(encoding="utf-8")
    assert re.search(pat, guide), (
        f"docs/guide/07-cli.md does not document `equip {verb.value}`"
    )


@pytest.mark.unit
@pytest.mark.parametrize("flag", _BUILD_VERBS)
def test_usage_documents_build_verbs(flag: str) -> None:
    """Every build verb flag appears in the build usage block + the guide."""
    usage = _context_usage()
    assert flag in usage, f"`context --help` build block omits {flag}"
    guide = _CLI_GUIDE.read_text(encoding="utf-8")
    assert flag in guide, f"docs/guide/07-cli.md build section omits {flag}"


@pytest.mark.unit
@pytest.mark.parametrize("flag", ["--feature", "--force"])
def test_usage_documents_council_batch_scoping_flags(flag: str) -> None:
    """council-batch gained --feature/--force (scoped + forced re-council); the
    `--help` USAGE block must show them, not just the handler/docstring."""
    usage = _context_usage()
    cb = usage.split("council-batch", 1)[-1][:400]
    assert flag in cb, f"`context --help` council-batch block omits {flag}"


@pytest.mark.unit
def test_usage_equipment_schema_version_current() -> None:
    """The version literal next to equipment.json tracks SCHEMA_VERSION."""
    usage = _context_usage()
    assert f"(v{SCHEMA_VERSION})" in usage, (
        f"`context --help` should show equipment.json (v{SCHEMA_VERSION})"
    )
    guide = _CLI_GUIDE.read_text(encoding="utf-8")
    assert f"schema v{SCHEMA_VERSION}" in guide, (
        f"docs/guide/07-cli.md should say equipment.json schema v{SCHEMA_VERSION}"
    )


@pytest.mark.unit
def test_usage_build_status_names_the_real_loop_closer() -> None:
    """`context --help` must name RECONCILE_HINT as build --status's loop closer,
    not a stale `rebuild --changed`; the mismatch made Claude skip the
    (non-destructive) reconcile."""
    from dummyindex.context.cli.build_loop.waves import RECONCILE_HINT

    usage = _context_usage()
    assert RECONCILE_HINT in usage, (
        f"`context --help` build --status text should name {RECONCILE_HINT!r}"
    )
    assert "rebuild --changed`." not in usage.split("--status reports")[-1][:200], (
        "build --status help still prescribes `rebuild --changed` as the closer"
    )


@pytest.mark.unit
def test_command_reference_documents_platform_agents_and_dedupe() -> None:
    """`--platform agents` (the platform-agnostic selector) and `--dedupe`
    (repair-on-reinstall duplicate removal) must be documented in the
    command reference."""
    text = _COMMAND_REFERENCE.read_text(encoding="utf-8")
    assert "--platform agents" in text, (
        f"{_COMMAND_REFERENCE.relative_to(_REPO_ROOT)} does not document "
        "`--platform agents`"
    )
    assert "--dedupe" in text, (
        f"{_COMMAND_REFERENCE.relative_to(_REPO_ROOT)} does not document `--dedupe`"
    )


@pytest.mark.unit
def test_skill_routing_names_every_top_level_command() -> None:
    """The /dummyindex skill's verb-recognition rule lists every CLI command.

    Keeps the skill's routing carve-out in sync with __main__'s real command
    set, so a new top-level command can't silently fall back to being treated
    as an index scope path.
    """
    from dummyindex.__main__ import TOP_LEVEL_COMMANDS

    skill = (_REPO_ROOT / "dummyindex" / "skills" / "skill.md").read_text(
        encoding="utf-8"
    )
    missing = [cmd for cmd in TOP_LEVEL_COMMANDS if cmd not in skill]
    assert not missing, (
        f"dummyindex/skills/skill.md routing rule omits commands: {missing}"
    )
