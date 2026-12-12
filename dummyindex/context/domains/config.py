"""Per-repo council preferences — `.context/config.json` (schema v5).

Stores onboarding **choices only** — never API keys, tokens or any secret (those
live in the user's Claude environment). v1-v4 configs migrate in memory on read,
keeping every choice. ``write_config`` is atomic (tmp + replace); ``read_config``
returns ``None`` when absent and raises ``ConfigError`` on malformed input. Both
take the ``.context/`` directory itself.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field, replace
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Any, TypeVar

from ..default_plugins import WiredEntry, WiredKind, default_wired
from ..shared.atomic_io import context_write_lock, write_text_atomic

if TYPE_CHECKING:
    from .requirements.models import Requirements

_E = TypeVar("_E", bound=Enum)

CONFIG_SCHEMA_VERSION = 5
# Schema versions ``from_dict`` accepts; v1-v4 are read-migrated in memory.
_SUPPORTED_SCHEMA_VERSIONS = frozenset({1, 2, 3, 4, 5})
CONFIG_REL = Path("config.json")

# Pre-alias version-pinned ``model`` values, read-migrated in memory. Each maps
# straight to a *current* :class:`ModelChoice` (single-hop, never chained); the
# family is kept, only the version label drops. Labels are generation-less on
# purpose, so a new Claude generation needs no entry: never re-pin a version.
_LEGACY_MODEL_VALUES = {
    "opus-4.7": "opus",
    "opus-4.8": "opus",
    "opus-5": "opus",
    "sonnet-4.6": "sonnet",
    "sonnet-5": "sonnet",
    "haiku-4.5": "haiku",
}


class ScopeKind(str, Enum):
    """What the user pointed the index at."""

    REPO = "repo"
    SUBDIR = "subdir"
    EXPLICIT = "explicit"


class CouncilMode(str, Enum):
    """How much synthesis effort the council spends."""

    LIGHT = "light"
    STANDARD = "standard"
    DEEP = "deep"


class ModelChoice(str, Enum):
    """Which model the council runs on — never silently defaulted.

    ``current`` delegates to the active host session (primarily the Codex choice).
    The named entries are Claude Code's generation-less agent-frontmatter labels,
    so each resolves to the current model in its family at dispatch time;
    superseded version-pinned values are read-migrated via
    :data:`_LEGACY_MODEL_VALUES`.
    """

    CURRENT = "current"
    OPUS = "opus"
    SONNET = "sonnet"
    HAIKU = "haiku"
    FABLE = "fable"


class DepthCommand(str, Enum):
    """A command whose council/build effort can be tuned per-command.

    A closed alphabet (the keys of ``Config.command_depths``). ``rebuild`` is
    deliberately absent — it is deterministic (no council stage to consume a
    depth), so a ``--depth`` on it would silently no-op.
    """

    INGEST = "ingest"
    RECONCILE = "reconcile"
    AUDIT = "audit"
    BUILD = "build"


DEFAULT_MODE = CouncilMode.STANDARD
DEFAULT_MODEL = ModelChoice.SONNET
DEFAULT_SCOPE = ScopeKind.REPO
DEFAULT_AUTO_REFRESH_HOOK = True
# PreToolUse doc-guard: on everywhere by default (engages even before a config
# exists); ``doc_guard_allow`` globs exempt a legitimately-published doc path.
DEFAULT_DOC_GUARD_ENABLED = True
DEFAULT_DOC_GUARD_ALLOW: tuple[str, ...] = ()
# A build recouncils automatically at the end; ``--no-recouncil`` (or this key
# set false) is the explicit opt-out.
DEFAULT_BUILD_AUTO_RECONCIL = True


class ConfigError(ValueError):
    """Malformed config.json, unknown enum value, or wrong field type."""


@dataclass(frozen=True)
class BuildPolicy:
    """The ``build`` policy object (v5): how a build run closes itself out.

    ``auto_recouncil`` — after the final accepted wave, run the maintain loop
    (``context maintain begin/next/…``) until it reports zero pending, then
    commit the re-anchor as ``chore(context): re-anchor``. Opt out durably by
    writing ``false`` here, or per-run with ``--no-recouncil``.
    """

    auto_recouncil: bool = DEFAULT_BUILD_AUTO_RECONCIL


def current_dummyindex_version() -> str:
    """The installed dummyindex CLI version, or ``"unknown"``.

    Single source of the ``importlib.metadata`` read; stamps
    ``config.dummyindex_version`` on every write and on a v1→v2 migration.
    """
    try:
        from importlib.metadata import version

        return version("dummyindex")
    except Exception:
        return "unknown"


@dataclass(frozen=True)
class Config:
    """The user's onboarding choices. Immutable — produce a new copy to change.

    ``scope``/``mode``/``model`` are ``(str, Enum)`` members (equal to plain
    strings); serialise with ``.value``. ``external_docs`` are extra doc-root
    strings; ``reconcile_exclude`` are fnmatch globs hidden from reconcile/drift.
    ``command_depths`` is ``(DepthCommand, CouncilMode)`` pairs serialised as a
    JSON object; ``wired`` is a tuple of :class:`WiredEntry`.
    ``default_plugins_enabled`` is three-state: ``True`` opted in, ``False``
    durable opt-out, ``None`` not applicable (Codex-only).
    """

    schema_version: int
    scope: ScopeKind
    scope_path: str | None
    mode: CouncilMode
    model: ModelChoice
    auto_refresh_hook: bool
    external_docs: tuple[str, ...] = ()
    reconcile_exclude: tuple[str, ...] = ()
    command_depths: tuple[tuple[DepthCommand, CouncilMode], ...] = ()
    wired: tuple[WiredEntry, ...] = ()
    default_plugins_enabled: bool | None = None
    dummyindex_version: str = "unknown"
    doc_guard_enabled: bool = DEFAULT_DOC_GUARD_ENABLED
    doc_guard_allow: tuple[str, ...] = DEFAULT_DOC_GUARD_ALLOW
    build: BuildPolicy = field(default_factory=BuildPolicy)

    def __post_init__(self) -> None:
        # Cross-field invariant: a subdir scope must name the subdir.
        if self.scope == ScopeKind.SUBDIR and not self.scope_path:
            raise ConfigError("config.scope_path is required when scope is 'subdir'")
        if self.default_plugins_enabled is not None and not isinstance(
            self.default_plugins_enabled, bool
        ):
            raise ConfigError("config.default_plugins_enabled must be boolean or null")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "scope": self.scope.value,
            "scope_path": self.scope_path,
            "mode": self.mode.value,
            "model": self.model.value,
            "auto_refresh_hook": self.auto_refresh_hook,
            "external_docs": list(self.external_docs),
            "reconcile_exclude": list(self.reconcile_exclude),
            "command_depths": {
                cmd.value: depth.value for cmd, depth in self.command_depths
            },
            "wired": [entry.to_dict() for entry in self.wired],
            "default_plugins_enabled": self.default_plugins_enabled,
            "dummyindex_version": self.dummyindex_version,
            "doc_guard_enabled": self.doc_guard_enabled,
            "doc_guard_allow": list(self.doc_guard_allow),
            "build": {"auto_recouncil": self.build.auto_recouncil},
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> Config:
        if not isinstance(payload, dict):
            raise ConfigError(
                f"config payload must be an object, got {type(payload).__name__}"
            )

        # Schema gate first: accept supported versions; reject bool/future.
        schema_version = payload.get("schema_version", CONFIG_SCHEMA_VERSION)
        # bool is a subclass of int, so isinstance(True, int) is True — reject
        # booleans explicitly and require a supported version.
        if (
            isinstance(schema_version, bool)
            or schema_version not in _SUPPORTED_SCHEMA_VERSIONS
        ):
            allowed = ", ".join(str(v) for v in sorted(_SUPPORTED_SCHEMA_VERSIONS))
            raise ConfigError(f"config.schema_version must be one of: {allowed}")
        is_v1 = schema_version == 1

        scope = _require_enum(payload, "scope", ScopeKind)
        mode = _require_enum(payload, "mode", CouncilMode)
        # Read-migrate a renamed model value before validation so a config
        # written before the rename keeps loading (preserves the choice).
        raw_model = payload.get("model")
        model_value = _LEGACY_MODEL_VALUES.get(raw_model, raw_model)
        model = _require_enum({"model": model_value}, "model", ModelChoice)

        scope_path = payload.get("scope_path")
        if scope_path is not None and not isinstance(scope_path, str):
            raise ConfigError("config.scope_path must be a string or null")

        auto_refresh_hook = payload.get("auto_refresh_hook", DEFAULT_AUTO_REFRESH_HOOK)
        if not isinstance(auto_refresh_hook, bool):
            raise ConfigError("config.auto_refresh_hook must be a boolean")

        raw_docs = payload.get("external_docs", ())
        if isinstance(raw_docs, (str, bytes)) or not _is_iterable(raw_docs):
            raise ConfigError("config.external_docs must be a list of strings")
        external_docs: tuple[str, ...] = tuple(str(d) for d in raw_docs)

        # Optional since a later schema rev; absent → empty (back-compat).
        raw_excl = payload.get("reconcile_exclude", ())
        if isinstance(raw_excl, (str, bytes)) or not _is_iterable(raw_excl):
            raise ConfigError("config.reconcile_exclude must be a list of strings")
        reconcile_exclude: tuple[str, ...] = tuple(str(g) for g in raw_excl)

        command_depths = _parse_command_depths(payload.get("command_depths"))
        wired = _parse_wired(payload, is_v1=is_v1)
        default_plugins_enabled = _parse_default_plugins_enabled(
            payload,
            schema_version=schema_version,
            wired=wired,
        )

        # v3 doc-guard. Absent (a v1/v2 config) → defaults (value-preserving
        # migration adds these keys without disturbing existing choices).
        doc_guard_enabled = payload.get("doc_guard_enabled", DEFAULT_DOC_GUARD_ENABLED)
        if not isinstance(doc_guard_enabled, bool):
            raise ConfigError("config.doc_guard_enabled must be a boolean")
        raw_allow = payload.get("doc_guard_allow", DEFAULT_DOC_GUARD_ALLOW)
        if isinstance(raw_allow, (str, bytes)) or not _is_iterable(raw_allow):
            raise ConfigError("config.doc_guard_allow must be a list of strings")
        doc_guard_allow: tuple[str, ...] = tuple(str(g) for g in raw_allow)

        # v5 build policy. Absent (a v1-v4 config) → the default (value-
        # preserving migration adds the key without disturbing choices).
        build = _parse_build_policy(payload.get("build"))

        # Descriptive, never a gate: tolerate any value. v1→v2 migration (and an
        # absent field) populate the current version.
        raw_version = payload.get("dummyindex_version")
        if raw_version is None:
            dummyindex_version = current_dummyindex_version()
        else:
            dummyindex_version = str(raw_version)

        return cls(
            schema_version=CONFIG_SCHEMA_VERSION,
            scope=scope,
            scope_path=scope_path,
            mode=mode,
            model=model,
            auto_refresh_hook=auto_refresh_hook,
            external_docs=external_docs,
            reconcile_exclude=reconcile_exclude,
            command_depths=command_depths,
            wired=wired,
            default_plugins_enabled=default_plugins_enabled,
            dummyindex_version=dummyindex_version,
            doc_guard_enabled=doc_guard_enabled,
            doc_guard_allow=doc_guard_allow,
            build=build,
        )


def _is_iterable(value: Any) -> bool:
    try:
        iter(value)
    except TypeError:
        return False
    return True


def _require_enum(payload: dict[str, Any], key: str, enum_cls: type[_E]) -> _E:
    """Validate ``payload[key]`` is a member of ``enum_cls``; return the member."""
    raw = payload.get(key)
    try:
        return enum_cls(raw)
    except ValueError as exc:
        allowed = ", ".join(m.value for m in enum_cls)
        raise ConfigError(f"config.{key}={raw!r} is not one of: {allowed}") from exc


def _coerce_enum(raw: Any, key: str, enum_cls: type[_E]) -> _E:
    """Validate ``raw`` is a member of ``enum_cls`` or raise ``ConfigError``.

    Mirrors :func:`_require_enum` but takes the value directly (the command_depths
    keys/values are not top-level payload keys).
    """
    try:
        return enum_cls(raw)
    except ValueError as exc:
        allowed = ", ".join(m.value for m in enum_cls)
        raise ConfigError(f"config.{key}={raw!r} is not one of: {allowed}") from exc


def _parse_command_depths(
    raw: Any,
) -> tuple[tuple[DepthCommand, CouncilMode], ...]:
    """Parse the ``command_depths`` JSON object into ordered enum pairs.

    Absent/empty → ``()``. An unknown command key raises ``ConfigError`` naming
    the valid commands (the ``DepthCommand`` ``ValueError`` path); an invalid
    depth value raises ``ConfigError`` naming the allowed depths.
    """
    if raw is None:
        return ()
    if not isinstance(raw, dict):
        raise ConfigError("config.command_depths must be an object")
    pairs: list[tuple[DepthCommand, CouncilMode]] = []
    for key, value in raw.items():
        command = _coerce_enum(key, "command_depths", DepthCommand)
        depth = _coerce_enum(value, f"command_depths.{key}", CouncilMode)
        pairs.append((command, depth))
    return tuple(pairs)


def _parse_wired(payload: dict[str, Any], *, is_v1: bool) -> tuple[WiredEntry, ...]:
    """Parse ``wired`` (v2) or migrate ``wire_superpowers`` (v1) in memory.

    v1 migration: ``wire_superpowers: true`` → :func:`default_wired`; ``false``
    → empty. v2: an absent/empty ``wired`` → ``()``; each entry is validated at
    the :meth:`WiredEntry.from_dict` boundary, re-raised as ``ConfigError``.
    """
    if is_v1 and "wired" not in payload:
        wire_superpowers = payload.get("wire_superpowers", True)
        if not isinstance(wire_superpowers, bool):
            raise ConfigError("config.wire_superpowers must be a boolean")
        return default_wired() if wire_superpowers else ()

    raw = payload.get("wired", ())
    if isinstance(raw, (str, bytes)) or not _is_iterable(raw):
        raise ConfigError("config.wired must be a list of entries")
    try:
        return tuple(WiredEntry.from_dict(e) for e in raw)
    except ValueError as exc:
        raise ConfigError(f"config.wired is invalid: {exc}") from exc


def _parse_build_policy(raw: Any) -> BuildPolicy:
    """Parse the ``build`` policy object (v5); absent → the default.

    A v1-v4 config carries no ``build`` key, so absence is the normal
    read-migration path (the default applies in memory; the next write
    persists it). Present-but-mistyped shapes raise ``ConfigError`` — a
    half-written policy must fail loudly, not silently flip the default.
    """
    if raw is None:
        return BuildPolicy()
    if not isinstance(raw, dict):
        raise ConfigError("config.build must be an object")
    auto = raw.get("auto_recouncil", DEFAULT_BUILD_AUTO_RECONCIL)
    if not isinstance(auto, bool):
        raise ConfigError("config.build.auto_recouncil must be a boolean")
    return BuildPolicy(auto_recouncil=auto)


def _parse_default_plugins_enabled(
    payload: dict[str, Any],
    *,
    schema_version: int,
    wired: tuple[WiredEntry, ...],
) -> bool | None:
    """Read v4 default state or infer it conservatively for a legacy config.

    v1 carried an explicit ``wire_superpowers`` boolean, so that value maps
    directly to the all-default state. In v2/v3, a non-empty ``wired`` ledger
    meant defaults were enabled and an empty ledger meant an explicit opt-out.
    The one exception is the exact host-aware Codex baseline introduced before
    v4: its empty ledger meant "not applicable", not "disabled".
    """
    if schema_version >= 4:
        # v4 made the explicit state required and v5 keeps that contract —
        # a current-schema config must never silently *infer* the plugin
        # policy from the ledger again.
        if "default_plugins_enabled" not in payload:
            raise ConfigError("config.default_plugins_enabled is required in schema 4")
        raw = payload["default_plugins_enabled"]
        if raw is not None and not isinstance(raw, bool):
            raise ConfigError("config.default_plugins_enabled must be boolean or null")
        return raw

    if schema_version == 1 and "wired" not in payload:
        # _parse_wired validated this field before this helper is reached.
        return payload.get("wire_superpowers", True)
    if not wired and _is_legacy_codex_baseline(payload):
        return None
    return bool(wired)


def _is_legacy_codex_baseline(payload: dict[str, Any]) -> bool:
    """Whether a v2/v3 payload is the canonical, unmodified Codex baseline."""
    return (
        payload.get("scope") == ScopeKind.REPO.value
        and payload.get("scope_path") is None
        and payload.get("mode") == DEFAULT_MODE.value
        and payload.get("model") == ModelChoice.CURRENT.value
        and payload.get("auto_refresh_hook") is False
        and payload.get("external_docs", []) == []
        and payload.get("reconcile_exclude", []) == []
        and payload.get("command_depths", {}) == {}
        and payload.get("doc_guard_enabled", DEFAULT_DOC_GUARD_ENABLED) is True
        and payload.get("doc_guard_allow", []) == []
    )


def default_config(*, platform: str = "claude") -> Config:
    """Return the non-interactive ``--defaults`` baseline for one host set.

    All use repo scope, standard mode, no external docs, and stamp the installed
    version. ``claude``: ``sonnet``, managed hooks on, ``wired`` seeded from
    ``default_plugins.DEFAULT_PLUGINS``. ``codex``: ``current``, hooks off, no
    plugins. ``both``: ``current``, hooks on, seeded ``wired``. Any other
    ``platform`` raises ``ConfigError`` (one host alphabet for every writer).
    """
    if platform not in {"claude", "codex", "both"}:
        raise ConfigError(f"platform={platform!r} is not one of: claude, codex, both")
    portable_model = platform in {"codex", "both"}
    return Config(
        schema_version=CONFIG_SCHEMA_VERSION,
        scope=DEFAULT_SCOPE,
        scope_path=None,
        mode=DEFAULT_MODE,
        model=ModelChoice.CURRENT if portable_model else DEFAULT_MODEL,
        auto_refresh_hook=platform != "codex",
        external_docs=(),
        command_depths=(),
        wired=() if platform == "codex" else default_wired(),
        default_plugins_enabled=None if platform == "codex" else True,
        dummyindex_version=current_dummyindex_version(),
        doc_guard_enabled=DEFAULT_DOC_GUARD_ENABLED,
        doc_guard_allow=DEFAULT_DOC_GUARD_ALLOW,
    )


def resolve_depth(
    context_dir: Path, command: DepthCommand, depth_flag: str | None
) -> CouncilMode:
    """Resolve the council mode for ``command``. Single seam for every caller.

    Precedence: ``depth_flag`` → ``config.command_depths[command]`` →
    ``config.mode`` → ``CouncilMode.STANDARD``. An invalid ``depth_flag`` raises
    ``ConfigError`` listing the allowed depths. ``audit/workspace.py`` delegates
    here so per-command depth is resolved one way for every command.
    """
    if depth_flag is not None:
        return _coerce_enum(depth_flag, "depth", CouncilMode)

    config = read_config(context_dir)
    if config is None:
        return CouncilMode.STANDARD
    for cmd, depth in config.command_depths:
        if cmd == command:
            return depth
    return config.mode


_TOML_NAME = "config.toml"


def has_config_toml(context_dir: Path) -> bool:
    """Whether ``config.toml`` owns the required plugins and skills."""
    return (context_dir / _TOML_NAME).exists()


def _read_config_json(context_dir: Path) -> Config | None:
    path = context_dir / CONFIG_REL
    if not path.exists():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        raise ConfigError(f"could not read config.json: {exc}") from exc
    return Config.from_dict(raw)


def read_config(context_dir: Path) -> Config | None:
    """Return the config if it exists; ``None`` otherwise.

    ``context_dir`` is the ``.context/`` directory itself (mirrors
    ``manifest.read_manifest``). Raises ``ConfigError`` on malformed JSON
    or a schema the loader rejects. When ``config.toml`` exists, its plugins
    and non-family skills replace ``wired``; ``config.json`` keeps its own.
    """
    config = _read_config_json(context_dir)
    if config is None or not has_config_toml(context_dir):
        return config
    try:
        req = _load_toml(context_dir)
    except ConfigError as exc:
        # Fail open: a broken toml must not block audit/build/install; keep json wired.
        print(f"warning: {exc}; using config.json wired", file=sys.stderr)
        return config
    return replace(config, wired=_wired_from_requirements(req))


def _load_toml(context_dir: Path) -> Requirements:
    from .requirements.errors import RequirementsError
    from .requirements.toml_io import read_requirements

    try:
        req = read_requirements(context_dir / _TOML_NAME)
    except RequirementsError as exc:
        raise ConfigError(f"could not read config.toml: {exc}") from exc
    if req is None:
        raise ConfigError("config.toml vanished while reading")
    return req


def _wired_from_requirements(req: Requirements) -> tuple[WiredEntry, ...]:
    from ...skills import RETIRED_SKILLS
    from .requirements.seed import _family_names

    # A committed toml may still list a retired skill; nobody can install it.
    hidden = {*_family_names(), *RETIRED_SKILLS}
    plugins = (
        WiredEntry(kind=WiredKind.PLUGIN, target=p.id, version=p.version)
        for p in req.plugins
    )
    skills = (
        WiredEntry(kind=WiredKind.SKILL, target=s.name)
        for s in req.skills
        if s.name not in hidden
    )
    return (*plugins, *skills)


def upsert_toml_wired(context_dir: Path, entries: tuple[WiredEntry, ...]) -> None:
    """Insert plugin ``entries`` missing from ``config.toml``; never rewrite a pin.

    An owner's existing block (id, version, extra) stays byte-for-byte; only ids
    absent from the file are appended. Skills and comments are left as they are.
    """
    from .requirements.errors import RequirementsError
    from .requirements.models import PluginRequirement
    from .requirements.seed import _constraint
    from .requirements.toml_io import write_requirements

    # The read and the write share one lock, or a parallel writer's plugin is lost.
    with context_write_lock(context_dir):
        cur = _load_toml(context_dir)
        owned = {p.id for p in cur.plugins}
        added = [
            PluginRequirement(id=e.target, version=_constraint(e.version))
            for e in entries
            if e.kind is WiredKind.PLUGIN and e.target not in owned
        ]
        if not added:
            return
        merged = (*cur.plugins, *added)
        try:
            write_requirements(context_dir / _TOML_NAME, replace(cur, plugins=merged))
        except RequirementsError as exc:
            raise ConfigError(f"could not write config.toml: {exc}") from exc


def read_doc_guard_settings(context_dir: Path) -> tuple[bool, tuple[str, ...]]:
    """Cheaply read the doc-guard settings off disk for the ``Write`` hook hot path.

    Returns ``(doc_guard_enabled, doc_guard_allow)``, reading only those two keys and
    never building a full :class:`Config`. Never raises: an absent, unreadable or
    non-object ``config.json`` gives ``(True, ())`` and a missing/mistyped key its
    default, so the guard engages even before ``.context/`` exists. The strict
    :meth:`Config.from_dict` stays the source of truth; this read is tolerant.
    """
    default = (DEFAULT_DOC_GUARD_ENABLED, DEFAULT_DOC_GUARD_ALLOW)
    try:
        raw = json.loads((context_dir / CONFIG_REL).read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return default
        enabled = raw.get("doc_guard_enabled", DEFAULT_DOC_GUARD_ENABLED)
        if not isinstance(enabled, bool):
            enabled = DEFAULT_DOC_GUARD_ENABLED
        raw_allow = raw.get("doc_guard_allow", DEFAULT_DOC_GUARD_ALLOW)
        if isinstance(raw_allow, (str, bytes)) or not _is_iterable(raw_allow):
            return (enabled, DEFAULT_DOC_GUARD_ALLOW)
        return (enabled, tuple(str(g) for g in raw_allow))
    except Exception:
        return default


def _needs_migration(raw: dict[str, Any]) -> bool:
    """Whether an on-disk config dict is stale and should be re-persisted.

    True when its schema predates the current one or its ``model`` is a renamed
    legacy value. Deliberately *not* triggered by a mere ``dummyindex_version``
    difference — that would churn ``config.json`` (and its git diff) on every
    ``install``. Only a substantive schema/value migration rewrites the file.
    """
    schema_version = raw.get("schema_version", CONFIG_SCHEMA_VERSION)
    if isinstance(schema_version, int) and not isinstance(schema_version, bool):
        if schema_version < CONFIG_SCHEMA_VERSION:
            return True
    return raw.get("model") in _LEGACY_MODEL_VALUES


def migrate_config_in_place(context_dir: Path) -> bool:
    """Migrate a loadable-but-stale ``config.json`` on disk; return whether it moved.

    A value-preserving round-trip (read -> normalise -> write), *not* a clobber:
    only a stale schema or renamed value is upgraded. Absent, current, or
    unreadable (unknown enum / malformed JSON) configs are left untouched and
    return ``False``. The installer uses this so ``/dummyindex-update`` heals
    repos whose config predates a rename.
    """
    path = context_dir / CONFIG_REL
    if not path.exists():
        return False
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return False
    if not isinstance(raw, dict) or not _needs_migration(raw):
        return False
    try:
        config = Config.from_dict(raw)
    except ConfigError:
        return False
    write_config(context_dir, config)
    return True


def reconcile_wired_with_equipment(context_dir: Path) -> bool:
    """Fold equip-installed plugins into ``config.wired``; return whether it moved.

    A v1→v2 migration or an older CLI's equip can leave an installed plugin missing;
    each ``equipment.json`` ``kind=plugin`` item whose name is absent from ``wired``
    is appended as a :class:`WiredEntry` after the existing entries. Best-effort,
    idempotent: an absent config is never materialised, an absent/unreadable
    manifest adds nothing, a no-op run rewrites nothing — each returns ``False``.
    """
    from dataclasses import replace

    try:
        config = read_config(context_dir)
    except ConfigError:
        return False
    if config is None:
        return False

    try:
        from .equip.enums import EquipmentKind
        from .equip.errors import EquipError
        from .equip.lifecycle.manifest import read_manifest
    except ImportError:  # pragma: no cover - defensive
        return False
    try:
        manifest = read_manifest(context_dir)
    except EquipError:
        return False

    existing = {entry.target for entry in config.wired}
    added: list[WiredEntry] = []
    for item in manifest.items:
        if item.kind != EquipmentKind.PLUGIN or item.name in existing:
            continue
        existing.add(item.name)
        added.append(
            WiredEntry(kind=WiredKind.PLUGIN, target=item.name, version=item.version)
        )
    if not added:
        return False

    if has_config_toml(context_dir):
        try:
            upsert_toml_wired(context_dir, tuple(added))
        except ConfigError as exc:
            print(f"warning: wired not recorded: {exc}", file=sys.stderr)
            return False
    else:
        write_config(context_dir, replace(config, wired=config.wired + tuple(added)))
    return True


def reconcile_default_plugins(context_dir: Path, *, platform: str) -> bool:
    """Reconcile reviewed defaults before a Claude-enabled wiring pass.

    ``platform=codex`` is deliberately mutation-free. For ``claude``/``both`` an
    explicit ``False`` stays a durable opt-out; ``None`` and ``True`` end opted in,
    with missing :func:`default_wired` entries appended after existing ones.
    No-op runs don't rewrite. A malformed config raises :class:`ConfigError`
    before any write so callers fail closed instead of falling back to defaults.
    """
    from dataclasses import replace

    if platform not in {"claude", "codex", "both"}:
        raise ConfigError(f"platform={platform!r} is not one of: claude, codex, both")
    if platform == "codex":
        return False

    config = read_config(context_dir)
    if config is None or config.default_plugins_enabled is False:
        return False

    existing = {entry.target for entry in config.wired}
    missing = tuple(entry for entry in default_wired() if entry.target not in existing)
    enabled = True
    if not missing and config.default_plugins_enabled is enabled:
        return False

    if has_config_toml(context_dir):
        if missing:
            upsert_toml_wired(context_dir, missing)
        if config.default_plugins_enabled is not enabled:
            json_config = _read_config_json(context_dir)
            if json_config is not None:
                write_config(
                    context_dir, replace(json_config, default_plugins_enabled=enabled)
                )
        return True

    write_config(
        context_dir,
        replace(
            config,
            wired=config.wired + missing,
            default_plugins_enabled=enabled,
        ),
    )
    return True


def write_config(context_dir: Path, config: Config) -> Path:
    """Atomically write ``config.json`` (tmp + replace) under ``context_dir``.

    Every write stamps ``dummyindex_version`` with the current CLI version, so it
    always names the last *config* writer (descriptive, not a gate).
    """
    from dataclasses import replace

    context_dir = context_dir.resolve()
    out_path = context_dir / CONFIG_REL
    out_path.parent.mkdir(parents=True, exist_ok=True)

    stamped = replace(config, dummyindex_version=current_dummyindex_version())
    payload = stamped.to_dict()
    write_text_atomic(out_path, json.dumps(payload, indent=2, sort_keys=False) + "\n")
    return out_path
