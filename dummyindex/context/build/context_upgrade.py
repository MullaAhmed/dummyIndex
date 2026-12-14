"""Bring an existing ``.context/`` forward to the installed CLI, once and safely.

Runs as one contained pipeline: each step records its failure and the next step still
runs. The version stamp moves last and only when no step failed, so a failed run is
retried by the next one. Deterministic refresh never re-clusters, and no step deletes
a file or installs a plugin.
"""

from __future__ import annotations

import contextlib
import dataclasses
import os
import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from dummyindex.context.build.meta import read_meta
from dummyindex.context.build.upgrade import _attempt
from dummyindex.context.versioning import VersionOrder, compare_versions, parse_version

if TYPE_CHECKING:
    import subprocess

    from dummyindex.context.build.enriched_refresh import RefreshResult

LOCK_REL = Path("cache") / "upgrade.lock"
LOCK_STALE_SECONDS = 600
GITIGNORE_WARNING = (
    ".claude/ is gitignored — teammates get this setup from .context/config.toml "
    "via the global dummyindex hooks"
)
STAMP_HELD_WARNING = "version stamp held back: a step failed; the next run retries"
GitRunner = Callable[..., "subprocess.CompletedProcess[str]"]


@dataclass(frozen=True)
class ContextMigration:
    """A one-off change to ``.context/`` keyed to the version that introduced it.

    ``apply`` returns True when it changed something. ``note`` tells the person what
    the migration could not rewrite itself; it is reported as ``needs rewrite``.
    """

    name: str
    introduced_in: str
    note: str
    apply: Callable[[Path], bool | None]


# Empty until a release needs a migration; keep it sorted by introduced_in.
CONTEXT_MIGRATIONS: tuple[ContextMigration, ...] = ()


def pending_migrations(
    stored: str | None, target: str, registry: tuple[ContextMigration, ...]
) -> tuple[ContextMigration, ...]:
    """Migrations introduced after ``stored`` and at or before ``target``.

    An unknown stored stamp runs every migration up to ``target``.
    """
    pending = []
    for migration in registry:
        if compare_versions(migration.introduced_in, target) is VersionOrder.NEWER:
            continue
        if stored is not None and parse_version(stored) is not None:
            if (
                compare_versions(stored, migration.introduced_in)
                is not VersionOrder.OLDER
            ):
                continue
        pending.append(migration)
    return tuple(pending)


@dataclass(frozen=True)
class UpgradeReport:
    steps: tuple[str, ...] = ()
    changed: bool = False
    adapters_written: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    skipped_paths: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()
    stamp_advanced: bool = False
    needs_rewrite: tuple[str, ...] = ()


def is_stale(context_dir: Path, cli_version: str) -> bool:
    """True when the stored stamp is older than ``cli_version`` (or unparseable).

    Reads only ``meta.json``. A missing or unreadable meta is not stale: there is no
    index to upgrade.
    """
    stored = _stored_version(context_dir)
    if stored is None:
        return False
    order = compare_versions(stored, cli_version)
    if order is VersionOrder.OLDER:
        return True
    return order is VersionOrder.UNKNOWN and parse_version(cli_version) is not None


def upgrade_project(
    project_root: Path,
    *,
    package_version: str,
    refresh: RefreshResult | None = None,
    runner: GitRunner,
) -> UpgradeReport:
    root = Path(project_root).resolve()
    context_dir = root / ".context"
    if not (context_dir / "meta.json").is_file():
        return UpgradeReport(warnings=("no .context/meta.json: nothing to upgrade",))
    stored = _stored_version(context_dir)
    if stored is None:
        return UpgradeReport(warnings=("meta.json unreadable: nothing upgraded",))
    if compare_versions(stored, package_version) is VersionOrder.NEWER:
        return UpgradeReport(warnings=("stamp newer than CLI",))

    stale = is_stale(context_dir, package_version)
    lock = context_dir / LOCK_REL
    if not _acquire_lock(lock):
        return UpgradeReport(warnings=("upgrade in progress",))
    try:
        with _lock_heartbeat(lock):
            return _run(
                root,
                context_dir,
                package_version=package_version,
                refresh=refresh,
                runner=runner,
                stale=stale,
                stored=stored,
            )
    finally:
        with contextlib.suppress(OSError):
            lock.unlink()


def _run(
    root: Path,
    context_dir: Path,
    *,
    package_version: str,
    refresh: RefreshResult | None,
    runner: GitRunner,
    stale: bool,
    stored: str | None,
) -> UpgradeReport:
    errors: list[str] = []
    warnings: list[str] = []
    needs_rewrite: list[str] = []
    skipped: list[str] = []
    adapters: list[str] = []
    steps: list[str] = []
    changed = False

    # 1. deterministic refresh (never re-clusters; the stamp is held back here).
    result = refresh
    if result is None:
        result = _attempt(
            "refresh", lambda: _deterministic_refresh(root, package_version), errors
        )
    if result is not None:
        errors.extend(f"refresh {artifact}: {err}" for artifact, err in result.failed)
        needs_rewrite.extend(result.needs_rewrite)
        warnings.extend(result.replaced)
        steps.append("refresh")

    # 2. config.toml (contract 8) and the legacy backfill (contract 3).
    claude_wired = bool(
        _attempt("claude-wiring", lambda: _claude_wired(root, context_dir), errors)
    )
    created = _attempt(
        "config",
        lambda: seed_config_toml(
            context_dir, cli_version=package_version, claude_wired=claude_wired
        ),
        errors,
    )
    if created:
        steps.append("config")
        changed = True
    legacy = _attempt("legacy", lambda: _backfill_legacy(context_dir), errors)
    if legacy is not None:
        steps.append("legacy")
        backfilled, without_evidence = legacy
        changed = changed or backfilled
        warnings.extend(
            f"specialist without evidence: {name} (see dummyindex-gc)"
            for name in without_evidence
        )

    # 3. equipment: pristine bodies, grounding sidecars, native adapters.
    equipment = _attempt(
        "equipment",
        lambda: _upgrade_equipment(
            root,
            context_dir,
            claude_wired=claude_wired,
            skipped=skipped,
            adapters=adapters,
            warnings=warnings,
        ),
        errors,
    )
    if equipment is not None:
        steps.append("equipment")
        changed = changed or equipment

    # 4. managed project hooks, only where the repo already has them.
    hooks = _attempt("hooks", lambda: _refresh_hooks(root), errors)
    if hooks:
        steps.append("hooks")
        changed = True

    # 5. the managed guidance blocks, only where the repo already has them.
    if _attempt("claude-md", lambda: _refresh_claude_md(root, warnings), errors):
        steps.append("claude-md")
        changed = True
    if _attempt("agents-md", lambda: _refresh_agents_md(root, warnings), errors):
        steps.append("agents-md")
        changed = True

    # 6. version-keyed migrations, after the refresh and hooks they build on.
    for migration in pending_migrations(stored, package_version, CONTEXT_MIGRATIONS):
        needs_rewrite.append(migration.note)
        applied = _attempt(
            f"migration {migration.name}",
            lambda m=migration: m.apply(context_dir),
            errors,
        )
        if applied is not None:
            steps.append(f"migration:{migration.name}")
            changed = changed or bool(applied)

    # 7. the gitignore warning, once: only on the run that moves the stamp.
    if stale:
        ignored = _attempt("gitignore", lambda: _is_gitignored(root, runner), errors)
        if ignored:
            warnings.append(GITIGNORE_WARNING)

    warnings.extend(f"needs rewrite: {note}" for note in needs_rewrite)

    # 8. the stamp, the true last step, and only when nothing failed.
    advanced = False
    if errors:
        warnings.append(STAMP_HELD_WARNING)
    else:
        advanced = (
            _attempt(
                "stamp",
                lambda: _advance_stamp(context_dir, package_version),
                errors,
            )
            or False
        )
        if advanced:
            steps.append("stamp")
            changed = True
            # A failure here is a warning: the stamp has already moved.
            late: list[str] = []
            _attempt("project-md", lambda: _refresh_version_line(context_dir), late)
            warnings.extend(late)

    return UpgradeReport(
        steps=tuple(steps),
        changed=changed,
        adapters_written=tuple(adapters),
        warnings=tuple(warnings),
        skipped_paths=tuple(skipped),
        errors=tuple(errors),
        stamp_advanced=advanced,
        needs_rewrite=tuple(needs_rewrite),
    )


def _deterministic_refresh(root: Path, package_version: str) -> RefreshResult:
    from dummyindex.context.build.enriched_refresh import (
        refresh_deterministic_artifacts,
    )

    return refresh_deterministic_artifacts(
        root, dummyindex_version=package_version, advance_stamp=False
    )


def _stored_version(context_dir: Path) -> str | None:
    try:
        return read_meta(context_dir / "meta.json").dummyindex_version
    except (OSError, ValueError):
        return None


def _refresh_version_line(context_dir: Path) -> bool:
    from dummyindex.context.build.navigation_refresh import refresh_version_line

    return refresh_version_line(context_dir)


def _advance_stamp(context_dir: Path, package_version: str) -> bool:
    from dummyindex.context.build.enriched_refresh import advance_version_stamp

    return advance_version_stamp(context_dir, package_version, allow_downgrade=False)


@contextlib.contextmanager
def _lock_heartbeat(path: Path) -> Iterator[None]:
    """Keep ``path`` fresh while a run is alive, so only a crashed run looks stale."""
    stop = threading.Event()

    def beat() -> None:
        while not stop.wait(LOCK_STALE_SECONDS / 4):
            with contextlib.suppress(OSError):
                os.utime(path)

    thread = threading.Thread(target=beat, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join()


def _acquire_lock(path: Path) -> bool:
    """Take ``path`` with ``O_EXCL``; a lock older than the stale window is reclaimed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                age = time.time() - path.stat().st_mtime
            except FileNotFoundError:
                continue
            if age < LOCK_STALE_SECONDS:
                return False
            with contextlib.suppress(FileNotFoundError):
                path.unlink()
            continue
        os.close(fd)
        return True
    return False


def _contained(root: Path, rel: str) -> Path | None:
    from dummyindex.context.domains.equip.generate.grounding import contained_path

    return contained_path(root, rel)


def _read_or_none(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def _is_specialist(item) -> bool:
    """Generated agents and skills: the kinds that get a sidecar and a native adapter."""
    from dummyindex.context.domains.equip.enums import EquipmentKind, EquipmentSource

    return item.source is EquipmentSource.GENERATED and item.kind in (
        EquipmentKind.AGENT,
        EquipmentKind.SKILL,
    )


def _is_templated_specialist(item) -> bool:
    """A generated specialist whose capability has a shipped template (core agents excluded)."""
    from dummyindex.context.domains.equip.enums import EquipmentSource
    from dummyindex.context.domains.equip.generate.catalog import capability_values
    from dummyindex.context.domains.equip.generate.specialists import (
        templated_capabilities,
    )

    if item.source is not EquipmentSource.GENERATED:
        return False
    templated = capability_values(templated_capabilities())
    return bool(capability_values(item.capabilities) & templated)


def _claude_wired(root: Path, context_dir: Path) -> bool:
    from dummyindex.context.domains.config import ConfigError, read_config
    from dummyindex.context.domains.equip.generate.adapters import native_adapter_path
    from dummyindex.context.domains.equip.lifecycle.manifest import read_manifest

    try:
        config = read_config(context_dir)
    except ConfigError:
        config = None
    if config is not None and config.auto_refresh_hook:
        return True
    for item in read_manifest(context_dir).items:
        rel = native_adapter_path(item)
        if rel is not None and (root / rel).is_file():
            return True
    return False


def seed_config_toml(
    context_dir: Path, *, cli_version: str, claude_wired: bool
) -> bool:
    """Create ``config.toml`` once from a parseable ``config.json``; never touch json.

    Public so the install and onboard writers can seed it right after they write
    ``config.json``; a later upgrade run would otherwise never backfill it.
    """
    from dummyindex.context.domains.config import ConfigError, read_config
    from dummyindex.context.domains.requirements import (
        seed_requirements,
        write_requirements,
    )

    if (context_dir / "config.toml").exists() or not (
        context_dir / "config.json"
    ).is_file():
        return False
    try:
        config = read_config(context_dir)
    except ConfigError:
        # Malformed config.json: create nothing and leave its bytes alone.
        return False
    if config is None:
        return False
    req = seed_requirements(
        config.wired,
        default_plugins_enabled=config.default_plugins_enabled is not False,
        cli_version=cli_version,
        claude_wired=claude_wired,
    )
    write_requirements(context_dir / "config.toml", req)
    return True


def _backfill_legacy(context_dir: Path) -> tuple[bool, tuple[str, ...]]:
    """Stamp ``requested_by=legacy`` on templated specialists; return (changed, unevidenced names)."""
    from dummyindex.context.domains.equip.enums import RequestedBy
    from dummyindex.context.domains.equip.generate import detect as equip_detect
    from dummyindex.context.domains.equip.generate.catalog import (
        specialists_without_evidence,
    )
    from dummyindex.context.domains.equip.lifecycle.manifest import (
        read_manifest,
        write_manifest,
    )

    manifest = read_manifest(context_dir)
    changed = False
    items = []
    templated: list = []
    for item in manifest.items:
        if not _is_templated_specialist(item):
            items.append(item)
            continue
        if item.requested_by is None:
            item = dataclasses.replace(item, requested_by=RequestedBy.LEGACY)
            changed = True
        templated.append(item)
        items.append(item)
    without: tuple[str, ...] = ()
    if templated:
        without = specialists_without_evidence(
            templated, equip_detect.detect_stack(context_dir)
        )
    if changed:
        write_manifest(context_dir, dataclasses.replace(manifest, items=tuple(items)))
    return changed, without


def _upgrade_equipment(
    root: Path,
    context_dir: Path,
    *,
    claude_wired: bool,
    skipped: list[str],
    adapters: list[str],
    warnings: list[str],
) -> bool:
    from dummyindex.context.domains.equip.generate import fresh as equip_fresh
    from dummyindex.context.domains.equip.generate.grounding import (
        write_grounding_sidecars,
    )
    from dummyindex.context.domains.equip.lifecycle import status as equip_status
    from dummyindex.context.domains.equip.lifecycle.manifest import (
        EQUIPMENT_REL,
        read_manifest,
    )
    from dummyindex.context.domains.equip.lifecycle.status import is_lifecycle_managed

    if not (context_dir / EQUIPMENT_REL).is_file():
        return False  # no equipment yet: nothing to render, adapt, or sidecar
    rendered = equip_fresh.fresh_rendered(root, context_dir)
    fresh = {item.name: content for item, _rel, content in rendered}
    fresh_items = {item.name: item for item, _rel, _content in rendered}
    for item in read_manifest(context_dir).items:
        if is_lifecycle_managed(item) and _contained(root, item.path) is None:
            skipped.append(item.path)
            fresh.pop(item.name, None)  # no fresh render, so refresh never writes it
            fresh_items.pop(item.name, None)

    # Pristine bodies only: refresh keeps user-modified and evolved items as they are.
    # fresh_items carries the detected project_binding (stack etc.) onto refreshed items.
    changed = bool(
        equip_status.refresh(
            root, fresh_renders=fresh, fresh_items=fresh_items
        ).refreshed
    )
    items = read_manifest(context_dir).items
    sidecars_changed, sidecars_skipped = write_grounding_sidecars(
        root, context_dir, items
    )
    skipped.extend(sidecars_skipped)
    changed = sidecars_changed or changed
    for item in items:
        if claude_wired and _is_specialist(item):
            changed = _write_adapter(root, item, skipped, adapters, warnings) or changed
    return changed


def _write_adapter(
    root: Path, item, skipped: list[str], adapters: list[str], warnings: list[str]
) -> bool:
    from dummyindex.context.domains.equip.generate.adapters import (
        adapter_description,
        native_adapter_path,
        write_native_adapter,
    )

    rel = native_adapter_path(item)
    if rel is None:
        return False
    rel_text = rel.as_posix()
    if _contained(root, rel_text) is None or _contained(root, item.path) is None:
        skipped.append(rel_text)
        return False
    body = _read_or_none(root / item.path)
    if body is None:
        return False
    before = _read_or_none(root / rel)
    # No prior: write_native_adapter replaces only pristine adapters and keeps user edits.
    message = write_native_adapter(root, item, description=adapter_description(body))
    if message:
        warnings.append(message)
    if _read_or_none(root / rel) == before:
        return False
    adapters.append(rel_text)
    return True


def _refresh_hooks(root: Path) -> bool:
    from dummyindex.context import hooks

    if not hooks.local_install_present(root):
        return False
    # hooks.install also writes the requirements gate/upgrade entries, stamped
    # with the CLI version it resolves itself; calling them again would duplicate work.
    result = hooks.install(root)
    if result.errors:
        raise RuntimeError("; ".join(f"{name}: {msg}" for name, msg in result.errors))
    return bool(result.installed or result.refreshed)


def _refresh_claude_md(root: Path, warnings: list[str]) -> bool:
    from dummyindex.context.output.bootstrap import refresh_managed_block

    try:
        return refresh_managed_block(root, root / ".claude" / "CLAUDE.md")
    except ValueError as exc:
        # Broken markers, bad UTF-8 or an out-of-project link need a person;
        # they must not hold the stamp back on every session.
        warnings.append(f".claude/CLAUDE.md not refreshed: {exc}")
        return False


def _refresh_agents_md(root: Path, warnings: list[str]) -> bool:
    from dummyindex.context.output.agents_md import refresh_project_agents_md

    try:
        return refresh_project_agents_md(root)
    except ValueError as exc:
        # Same rule as CLAUDE.md; a too-small Codex byte budget also lands here.
        warnings.append(f"AGENTS.md not refreshed: {exc}")
        return False


def _is_gitignored(root: Path, runner: GitRunner) -> bool:
    try:
        proc = runner(root, "check-ignore", "-q", ".claude/settings.json")
    except OSError:
        return False
    return proc.returncode == 0
