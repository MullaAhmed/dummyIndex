"""Tests for the Claude Code + Codex installer surfaces."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import replace
from importlib import import_module
from pathlib import Path

import pytest

import dummyindex.context.default_plugins as default_plugins_module
from dummyindex.context.default_plugins import (
    DEFAULT_PLUGINS,
    SKIP_INSTALL_ENV,
    RunResult,
    WiredEntry,
    WiredKind,
    default_wired,
)
from dummyindex.context.domains.config import (
    CONFIG_SCHEMA_VERSION,
    default_config,
    read_config,
    write_config,
)
from dummyindex.context.installer import (
    CODEX_SKILL_REL,
    SKILL_REL,
    LinkMode,
    install,
    parse_install_args,
    parse_uninstall_args,
    uninstall,
)
from dummyindex.context.output.bootstrap import ALWAYS_ON_OUTPUT_POLICY
from tests.paths import FIXTURES_DIR


class _RecordingRunner:
    """Successful injected Claude runner with exact argv/provenance capture."""

    def __init__(self, capture_output: Callable[[], str] | None = None) -> None:
        self.calls: list[tuple[str, ...]] = []
        self.output_before_first_call: str | None = None
        self._capture_output = capture_output

    def __call__(self, argv: list[str], _cwd: Path) -> RunResult:
        if not self.calls and self._capture_output is not None:
            self.output_before_first_call = self._capture_output()
        self.calls.append(tuple(argv))
        return RunResult(0, "ok", "")


_DEFAULT_TARGETS = tuple(plugin.target for plugin in DEFAULT_PLUGINS)
installer_module = import_module("dummyindex.context.installer.install")


@pytest.mark.unit
def test_parse_defaults_user_scope_no_dir() -> None:
    """Flagless install defaults to ``platform="both"`` + ``LinkMode.AUTO``."""
    assert parse_install_args([]) == (
        "user",
        None,
        False,
        False,
        False,
        False,
        "both",
        None,
        False,
        LinkMode.AUTO,
    )


@pytest.mark.unit
def test_parse_scope_long_form() -> None:
    assert parse_install_args(["--scope", "project"]) == (
        "project",
        None,
        False,
        False,
        False,
        False,
        "both",
        None,
        False,
        LinkMode.AUTO,
    )


@pytest.mark.unit
def test_parse_scope_equals_form() -> None:
    assert parse_install_args(["--scope=project"]) == (
        "project",
        None,
        False,
        False,
        False,
        False,
        "both",
        None,
        False,
        LinkMode.AUTO,
    )


@pytest.mark.unit
def test_parse_dir_long_form(tmp_path: Path) -> None:
    (
        scope,
        project_dir,
        skill_only,
        no_onboarding,
        defaults,
        no_superpowers,
        platform,
        dedupe,
        force_downgrade,
        link_mode,
    ) = parse_install_args(["--scope", "project", "--dir", str(tmp_path)])
    assert scope == "project"
    assert project_dir == tmp_path
    assert skill_only is False
    assert no_onboarding is False
    assert defaults is False
    assert no_superpowers is False
    assert platform == "both"
    assert dedupe is None
    assert force_downgrade is False
    assert link_mode is LinkMode.AUTO


@pytest.mark.unit
def test_parse_dir_equals_form(tmp_path: Path) -> None:
    scope, project_dir, skill_only, _no_onboarding, _defaults, *_ = parse_install_args(
        [f"--dir={tmp_path}"]
    )
    assert scope == "user"
    assert project_dir == tmp_path
    assert skill_only is False


@pytest.mark.unit
def test_parse_skill_only_flag() -> None:
    """`--skill-only` opts out of the auto-init step added in v0.13.4."""
    assert parse_install_args(["--skill-only"]) == (
        "user",
        None,
        True,
        False,
        False,
        False,
        "both",
        None,
        False,
        LinkMode.AUTO,
    )
    assert parse_install_args(["--scope=project", "--skill-only"]) == (
        "project",
        None,
        True,
        False,
        False,
        False,
        "both",
        None,
        False,
        LinkMode.AUTO,
    )


@pytest.mark.unit
def test_parse_no_onboarding_and_defaults_flags() -> None:
    """v0.14: --no-onboarding and --defaults document the CI intent."""
    assert parse_install_args(["--no-onboarding"]) == (
        "user",
        None,
        False,
        True,
        False,
        False,
        "both",
        None,
        False,
        LinkMode.AUTO,
    )
    assert parse_install_args(["--defaults"]) == (
        "user",
        None,
        False,
        False,
        True,
        False,
        "both",
        None,
        False,
        LinkMode.AUTO,
    )
    assert parse_install_args(["--no-onboarding", "--defaults"]) == (
        "user",
        None,
        False,
        True,
        True,
        False,
        "both",
        None,
        False,
        LinkMode.AUTO,
    )


@pytest.mark.unit
@pytest.mark.parametrize("flag", ["--no-default-plugins", "--no-superpowers"])
def test_parse_default_plugin_opt_out_aliases(flag: str) -> None:
    assert parse_install_args([flag]) == (
        "user",
        None,
        False,
        False,
        False,
        True,
        "both",
        None,
        False,
        LinkMode.AUTO,
    )
    assert parse_install_args([])[6] == "both"


@pytest.mark.unit
def test_parse_install_accepts_dedupe_flag(tmp_path: Path) -> None:
    """`--dedupe <user|project>` parses into the tuple's (dedupe, force_downgrade)
    slice; the trailing resolved `LinkMode` is tested separately."""
    assert parse_install_args(["--dedupe", "user"])[7:9] == (
        "user",
        False,
    )
    assert parse_install_args(["--dedupe=project"])[7:9] == (
        "project",
        False,
    )


@pytest.mark.unit
def test_parse_install_rejects_invalid_dedupe_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc:
        parse_install_args(["--dedupe", "bogus"])
    assert exc.value.code == 2
    assert "--dedupe must be user|project" in capsys.readouterr().err


@pytest.mark.unit
def test_parse_install_accepts_force_downgrade_flag() -> None:
    assert parse_install_args(["--force-downgrade"])[7:9] == (None, True)
    assert parse_install_args([])[7:9] == (None, False)


@pytest.mark.integration
def test_install_project_scope_writes_repo_skill(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    install(scope="project", project_dir=tmp_path)
    expected = tmp_path / SKILL_REL
    assert expected.exists()
    body = expected.read_text(encoding="utf-8")
    assert "dummyindex" in body
    # Project install must NOT touch the user-global ~/.claude/CLAUDE.md
    out = capsys.readouterr().out
    assert "~/.claude/CLAUDE.md" not in out
    assert "skill registered" not in out


@pytest.mark.integration
def test_install_codex_project_scope_writes_discoverable_skill_family(
    tmp_path: Path,
) -> None:
    install(
        scope="project",
        project_dir=tmp_path,
        skill_only=True,
        platform="codex",
    )

    main = tmp_path / CODEX_SKILL_REL
    assert main.exists()
    body = main.read_text(encoding="utf-8")
    assert body.startswith("---\n")
    assert "## Portable host compatibility" in body
    assert "**Claude Code**" in body
    assert "**Skill-native hosts**" in body
    assert "**Generic fallback**" in body
    assert "never write `.claude/**`" in body
    assert "ask the user directly" in body
    assert "running in **Codex**" not in body
    assert not re.search(r"(?m)^## Codex host compatibility\b", body)

    skills_root = tmp_path / ".agents" / "skills"
    for name in (
        "dummyindex-remember",
        "dummyindex-plan",
        "dummyindex-equip",
        "dummyindex-build",
        "dummyindex-audit",
        "dummyindex-gc",
        "dummyindex-update",
    ):
        sibling = skills_root / name / "SKILL.md"
        assert sibling.exists(), f"missing sibling skill {name}"
        sibling_body = sibling.read_text(encoding="utf-8")
        assert "## Portable host compatibility" in sibling_body
        assert not re.search(r"(?m)^## Codex host compatibility\b", sibling_body)

    build_skill = skills_root / "dummyindex-build" / "SKILL.md"
    build_text = build_skill.read_text(encoding="utf-8")
    reconcile_rel = Path("../dummyindex/council/65-reconcile.md")
    assert reconcile_rel.as_posix() in build_text
    assert (build_skill.parent / reconcile_rel).resolve().is_file()

    assert not (tmp_path / ".claude").exists()


@pytest.mark.unit
def test_render_skill_agents_platform_has_portable_host_preamble() -> None:
    from dummyindex.context.installer.common import render_skill

    src = "---\nname: dummyindex\ndescription: test\n---\nbody text\n"

    rendered = render_skill(src, platform="codex")

    assert "**Claude Code**" in rendered
    assert "**Skill-native hosts**" in rendered
    assert "**Generic fallback**" in rendered
    assert "never write `.claude/**`" in rendered
    assert "ask the user directly" in rendered
    assert "running in **Codex**" not in rendered
    assert not re.search(r"(?m)^## Codex host compatibility\b", rendered)


@pytest.mark.unit
def test_render_skill_strips_test_anchor_markers() -> None:
    """`render_skill()` strips the shipped `skill.md`'s `test-anchor:*` markers.

    `tests/context/cli/test_cli_doc_sync_policy_canary.py` uses the
    `test-anchor:policy-{restatement,selfapply}` markers as test-only scaffolding,
    so an installed `SKILL.md` carries none of them, but keeps the prose they delimit.
    """
    from dummyindex.context.installer.common import _skill_src, render_skill

    src = _skill_src("skill.md").read_text(encoding="utf-8")
    assert "test-anchor:" in src, (
        "fixture drifted: skill.md no longer carries the canary markers"
    )

    for platform in ("claude", "codex"):
        rendered = render_skill(src, platform=platform)
        assert "test-anchor:" not in rendered, (
            f"platform={platform!r}: rendered skill still carries a test-anchor: marker"
        )
        assert "policy-restatement" not in rendered
        assert "policy-selfapply" not in rendered
        # The prose the markers delimited must survive the strip.
        flat = " ".join(rendered.split()).lower()
        assert "do not wait for an explicit plugin/skill invocation" in flat
        assert "disable-model-invocation: true" in flat


@pytest.mark.unit
def test_normalize_platform_arg_maps_agents_alias_to_codex_token() -> None:
    from dummyindex.context.installer.common import normalize_platform_arg

    assert normalize_platform_arg("agents") == "codex"
    assert normalize_platform_arg("claude") == "claude"
    assert normalize_platform_arg("both") == "both"


@pytest.mark.unit
def test_normalize_platform_arg_codex_alias_warns_once_on_stderr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import dummyindex.context.installer.common as common_module

    monkeypatch.setattr(common_module, "_CODEX_PLATFORM_ALIAS_WARNED", False)

    assert common_module.normalize_platform_arg("codex") == "codex"
    assert common_module.normalize_platform_arg("codex") == "codex"
    assert common_module.normalize_platform_arg("codex") == "codex"

    err = capsys.readouterr().err
    assert err.count("deprecated") == 1


@pytest.mark.unit
def test_normalize_platform_arg_rejects_unknown_value() -> None:
    from dummyindex.context.installer.common import normalize_platform_arg

    with pytest.raises(ValueError):
        normalize_platform_arg("cursor")


@pytest.mark.unit
def test_agents_skill_rel_is_codex_skill_rel_alias() -> None:
    from dummyindex.context.installer.common import AGENTS_SKILL_REL

    assert AGENTS_SKILL_REL is CODEX_SKILL_REL


@pytest.mark.integration
@pytest.mark.parametrize(
    "linked_rel",
    [
        Path(".agents"),
        Path(".agents/skills/dummyindex"),
        Path(".agents/skills/dummyindex/agents"),
        Path(".agents/skills/dummyindex-plan"),
        Path(".agents/skills/dummyindex-audit/agents"),
    ],
)
def test_install_refuses_symlinked_skill_directory_without_touching_target(
    tmp_path: Path, linked_rel: Path
) -> None:
    _require_real_symlinks(tmp_path)
    target = tmp_path / "external-skill-directory"
    target.mkdir()
    sentinel = target / "keep.txt"
    sentinel.write_text("external content\n", encoding="utf-8")
    linked_dir = tmp_path / linked_rel
    linked_dir.parent.mkdir(parents=True, exist_ok=True)
    linked_dir.symlink_to(target, target_is_directory=True)

    with pytest.raises(SystemExit) as exc:
        install(
            scope="project",
            project_dir=tmp_path,
            skill_only=True,
            platform="codex",
        )

    assert exc.value.code == 1
    assert linked_dir.is_symlink()
    assert sentinel.read_text(encoding="utf-8") == "external content\n"
    assert not (tmp_path / ".agents" / "skills" / "dummyindex-update").exists()


@pytest.mark.integration
def test_flagless_default_still_refuses_symlinked_agents_with_remediation(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A flagless `install` with a symlinked `.agents` skill dir still refuses,
    but names a way out (`--platform claude`): before the default became "both",
    this repo installed fine."""
    _require_real_symlinks(tmp_path)
    target = tmp_path / "external-agents-directory"
    target.mkdir()
    linked_dir = tmp_path / ".agents" / "skills" / "dummyindex"
    linked_dir.parent.mkdir(parents=True, exist_ok=True)
    linked_dir.symlink_to(target, target_is_directory=True)

    with pytest.raises(SystemExit) as exc:
        install(scope="project", project_dir=tmp_path, skill_only=True)  # flagless

    assert exc.value.code == 1
    assert linked_dir.is_symlink()
    err = capsys.readouterr().err
    assert "refusing to install through managed directory symlink" in err
    assert "--platform claude" in err


@pytest.mark.integration
@pytest.mark.parametrize(
    ("platform", "host_root", "installed_rel"),
    [
        ("claude", ".claude", SKILL_REL),
        ("codex", ".agents", CODEX_SKILL_REL),
    ],
)
def test_user_scope_install_and_uninstall_follow_host_root_dotfiles_symlink(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    platform: str,
    host_root: str,
    installed_rel: Path,
) -> None:
    _require_real_symlinks(tmp_path)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    dotfiles_target = fake_home / "dotfiles" / host_root.lstrip(".")
    dotfiles_target.mkdir(parents=True)
    host_link = fake_home / host_root
    host_link.symlink_to(dotfiles_target, target_is_directory=True)
    clean_cwd = tmp_path / "cwd"
    clean_cwd.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    monkeypatch.chdir(clean_cwd)

    install(scope="user", skill_only=True, platform=platform)

    assert host_link.is_symlink()
    assert (fake_home / installed_rel).is_file()
    if platform == "claude":
        assert (host_link / "commands" / "tokens.md").is_file()

    uninstall(scope="user", platform=platform)

    assert host_link.is_symlink()
    assert not (fake_home / installed_rel).exists()
    if platform == "claude":
        assert not (host_link / "commands" / "tokens.md").exists()


@pytest.mark.integration
@pytest.mark.parametrize("invalid_target", ["dangling", "loop", "file"])
def test_user_scope_install_rejects_unusable_host_root_symlink_cleanly(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    invalid_target: str,
) -> None:
    _require_real_symlinks(tmp_path)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    host_link = fake_home / ".agents"
    if invalid_target == "dangling":
        host_link.symlink_to(fake_home / "missing", target_is_directory=True)
    elif invalid_target == "loop":
        host_link.symlink_to(host_link, target_is_directory=True)
    else:
        target_file = fake_home / "agents-file"
        target_file.write_text("not a directory\n", encoding="utf-8")
        host_link.symlink_to(target_file)
    clean_cwd = tmp_path / "cwd"
    clean_cwd.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    monkeypatch.chdir(clean_cwd)

    with pytest.raises(SystemExit) as exc:
        install(scope="user", skill_only=True, platform="codex")

    assert exc.value.code == 1
    assert "refusing to install through user host root symlink" in (
        capsys.readouterr().err
    )
    assert host_link.is_symlink()


@pytest.mark.integration
def test_user_scope_both_prevalidates_host_root_links_before_any_write(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _require_real_symlinks(tmp_path)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    (fake_home / ".agents").symlink_to(
        fake_home / "missing-agents", target_is_directory=True
    )
    clean_cwd = tmp_path / "cwd"
    clean_cwd.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    monkeypatch.chdir(clean_cwd)

    with pytest.raises(SystemExit) as exc:
        install(scope="user", skill_only=True, platform="both")

    assert exc.value.code == 1
    assert not (fake_home / ".claude").exists()


@pytest.mark.integration
def test_user_scope_host_root_symlink_does_not_allow_deeper_skill_symlink(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _require_real_symlinks(tmp_path)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    agents_target = fake_home / "dotfiles" / "agents"
    linked_skill = agents_target / "skills" / "dummyindex"
    linked_skill.parent.mkdir(parents=True)
    external = fake_home / "external-skill"
    external.mkdir()
    sentinel = external / "keep.txt"
    sentinel.write_text("user content\n", encoding="utf-8")
    linked_skill.symlink_to(external, target_is_directory=True)
    (fake_home / ".agents").symlink_to(agents_target, target_is_directory=True)
    clean_cwd = tmp_path / "cwd"
    clean_cwd.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    monkeypatch.chdir(clean_cwd)

    with pytest.raises(SystemExit) as exc:
        install(scope="user", skill_only=True, platform="codex")

    assert exc.value.code == 1
    assert linked_skill.is_symlink()
    assert sentinel.read_text(encoding="utf-8") == "user content\n"


@pytest.mark.integration
def test_install_preserves_foreign_companion_symlink_and_reports_incomplete(
    tmp_path: Path,
) -> None:
    _require_real_symlinks(tmp_path)
    agents_dir = tmp_path / ".agents" / "skills" / "dummyindex-audit" / "agents"
    agents_dir.mkdir(parents=True)
    external = tmp_path / "external-security.md"
    external.write_text("external content\n", encoding="utf-8")
    destination = agents_dir / "security.md"
    destination.symlink_to(external)

    with pytest.raises(SystemExit) as exc:
        install(
            scope="project", project_dir=tmp_path, skill_only=True, platform="codex"
        )
    assert exc.value.code == 1

    assert destination.is_symlink()
    assert destination.is_file()
    assert external.read_text(encoding="utf-8") == "external content\n"


@pytest.mark.integration
def test_install_both_writes_both_host_skill_trees(tmp_path: Path) -> None:
    install(
        scope="project",
        project_dir=tmp_path,
        skill_only=True,
        platform="both",
    )

    assert (tmp_path / SKILL_REL).exists()
    assert (tmp_path / CODEX_SKILL_REL).exists()
    assert (tmp_path / ".claude" / "commands" / "tokens.md").exists()


@pytest.mark.integration
def test_uninstall_codex_on_linked_layout_sweeps_claude_links_too(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    install(
        scope="project",
        project_dir=tmp_path,
        skill_only=True,
        platform="both",
    )

    uninstall(scope="project", project_dir=tmp_path, platform="codex")

    assert not (tmp_path / CODEX_SKILL_REL).exists()
    assert not (tmp_path / ".agents" / "skills" / "dummyindex-plan").exists()

    from dummyindex.context.installer.common import _SIBLING_SKILLS

    # A linked Claude side owns no bytes, so every family is gone, not merely dangling.
    for family in ("dummyindex", *(sib for _sub, sib in _SIBLING_SKILLS)):
        fd = tmp_path / ".claude" / "skills" / family
        assert not fd.exists()
        assert not fd.is_symlink()

    # The agents-narrowing sweep never touches real Claude-side bytes
    # outside the linked skill tree.
    assert (tmp_path / ".claude" / "commands" / "tokens.md").exists()

    captured = capsys.readouterr()
    assert "the Claude Code surface at" in captured.err
    assert "--platform claude" in captured.out


@pytest.mark.integration
def test_uninstall_unlinks_symlinked_skill_dirs_without_touching_targets(
    tmp_path: Path,
) -> None:
    _require_real_symlinks(tmp_path)
    skills_root = tmp_path / ".agents" / "skills"
    skills_root.mkdir(parents=True)
    main_target = tmp_path / "external-main"
    main_target.mkdir()
    (main_target / "SKILL.md").write_text("main target\n", encoding="utf-8")
    (main_target / "agents").mkdir()
    (main_target / "agents" / "keep.md").write_text("keep main\n", encoding="utf-8")
    main_link = skills_root / "dummyindex"
    main_link.symlink_to(main_target, target_is_directory=True)

    sibling_target = tmp_path / "external-plan"
    sibling_target.mkdir()
    (sibling_target / "SKILL.md").write_text("plan target\n", encoding="utf-8")
    sibling_link = skills_root / "dummyindex-plan"
    sibling_link.symlink_to(sibling_target, target_is_directory=True)

    uninstall(scope="project", project_dir=tmp_path, platform="codex")

    assert not main_link.is_symlink()
    assert not sibling_link.is_symlink()
    assert (main_target / "SKILL.md").read_text(encoding="utf-8") == "main target\n"
    assert (main_target / "agents" / "keep.md").read_text(encoding="utf-8") == (
        "keep main\n"
    )
    assert (sibling_target / "SKILL.md").read_text(encoding="utf-8") == (
        "plan target\n"
    )


@pytest.mark.integration
def test_uninstall_does_not_follow_nested_sibling_directory_symlink(
    tmp_path: Path,
) -> None:
    _require_real_symlinks(tmp_path)
    sibling = tmp_path / ".agents" / "skills" / "dummyindex-plan"
    sibling.mkdir(parents=True)
    from dummyindex.context.installer.ownership import sync_family

    sync_family(
        sibling, {"SKILL.md": "installed\n"}, family="dummyindex-plan", version="1.0.0"
    )
    external = tmp_path / "external-nested"
    external.mkdir()
    (external / "keep.md").write_text("keep nested\n", encoding="utf-8")
    (sibling / "nested").symlink_to(external, target_is_directory=True)

    uninstall(scope="project", project_dir=tmp_path, platform="codex")

    assert sibling.is_dir()
    assert not (sibling / "SKILL.md").exists()
    assert (sibling / "nested").is_symlink()
    assert (external / "keep.md").read_text(encoding="utf-8") == "keep nested\n"


def _require_real_symlinks(tmp_path: Path) -> None:
    """Skip the calling test when this environment cannot create symlinks."""
    probe = tmp_path / ".uninstall-sweep-capability-probe"
    target = tmp_path / ".uninstall-sweep-capability-target"
    target.mkdir(exist_ok=True)
    try:
        probe.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("this environment cannot create symlinks")
        return
    probe.unlink()


def _build_linked_layout(tmp_path: Path) -> tuple[str, ...]:
    """Build a stamped `.agents/skills/<family>` tree per family and link the Claude
    side with `create_family_links`. Returns the 8 family names, main first."""
    from dummyindex.context.installer.common import _SIBLING_SKILLS, PACKAGE_VERSION
    from dummyindex.context.installer.link import create_family_links

    families = ("dummyindex", *(label for _name, label in _SIBLING_SKILLS))
    agents_root = tmp_path / ".agents" / "skills"
    for family in families:
        family_dir = agents_root / family
        from dummyindex.context.installer.ownership import sync_family

        sync_family(
            family_dir,
            {"SKILL.md": f"---\nname: {family}\ndescription: test\n---\nbody\n"},
            family=family,
            version=PACKAGE_VERSION,
        )

    result = create_family_links(tmp_path)
    assert not result.errors, result.errors
    return families


@pytest.mark.integration
def test_uninstall_platform_claude_on_linked_layout_removes_every_link(
    tmp_path: Path,
) -> None:
    """LOCKED: on a linked layout `--platform claude` removes exactly the 8 Claude-side
    links via the no-follow removal and leaves the real `.agents` targets intact."""
    _require_real_symlinks(tmp_path)
    families = _build_linked_layout(tmp_path)
    claude_root = tmp_path / ".claude" / "skills"
    agents_root = tmp_path / ".agents" / "skills"
    for family in families:
        assert (claude_root / family).is_symlink(), family

    uninstall(scope="project", project_dir=tmp_path, platform="claude")

    for family in families:
        assert not (claude_root / family).exists(), family
        assert not (claude_root / family).is_symlink(), family
        # The real .agents target is untouched -- --platform claude never
        # removes the codex family, so no dangling-link sweep ever runs.
        assert (agents_root / family / "SKILL.md").exists(), family
        assert (agents_root / family / ".dummyindex_version").exists(), family


@pytest.mark.integration
def test_uninstall_platform_agents_sweeps_dangling_claude_links_and_spares_foreign(
    tmp_path: Path,
) -> None:
    """`--platform agents` removes every `.agents` tree and sweeps the Claude links
    it leaves dangling: an owned link must never dangle after uninstall. A FOREIGN
    link in a family slot survives, though its `.agents` sibling is still removed."""
    _require_real_symlinks(tmp_path)
    families = _build_linked_layout(tmp_path)
    claude_root = tmp_path / ".claude" / "skills"
    agents_root = tmp_path / ".agents" / "skills"

    # Point ONE family's Claude-side link at an unrelated dir: `classify_family_link`
    # then reports FOREIGN, never OURS_DANGLING, so the sweep must never remove it.
    foreign_family = "dummyindex-audit"
    assert foreign_family in families  # precondition: a real sibling label
    foreign_link = claude_root / foreign_family
    foreign_target = tmp_path / "external-foreign-target"
    foreign_target.mkdir()
    (foreign_target / "keep.md").write_text("do not touch\n", encoding="utf-8")
    foreign_link.unlink()
    foreign_link.symlink_to(foreign_target, target_is_directory=True)

    uninstall(scope="project", project_dir=tmp_path, platform="agents")

    # The real .agents tree is gone for every family, including the one
    # whose Claude-side link is foreign.
    for family in families:
        assert not (agents_root / family).exists(), family

    for family in families:
        if family == foreign_family:
            continue
        assert not (claude_root / family).exists(), family
        assert not (claude_root / family).is_symlink(), family

    # FOREIGN survives untouched, and its own target is untouched too.
    assert foreign_link.is_symlink()
    assert foreign_link.resolve() == foreign_target.resolve()
    assert (foreign_target / "keep.md").read_text(encoding="utf-8") == (
        "do not touch\n"
    )


@pytest.mark.integration
def test_uninstall_codex_removes_managed_project_guidance_only(
    tmp_path: Path,
) -> None:
    from dummyindex.context.output.agents_md import (
        AGENTS_BEGIN_MARKER,
        bootstrap_project_agents_md,
    )

    agents_md = tmp_path / "AGENTS.md"
    agents_md.write_text("# Team rules\n\nKeep this.\n", encoding="utf-8")
    bootstrap_project_agents_md(tmp_path)
    install(
        scope="project",
        project_dir=tmp_path,
        skill_only=True,
        platform="codex",
    )

    uninstall(scope="project", project_dir=tmp_path, platform="codex")

    assert agents_md.exists()
    text = agents_md.read_text(encoding="utf-8")
    assert "# Team rules" in text
    assert "Keep this." in text
    assert AGENTS_BEGIN_MARKER not in text


@pytest.mark.integration
def test_uninstall_codex_reports_malformed_override_and_cleans_standard(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from dummyindex.context.output.agents_md import (
        AGENTS_BEGIN_MARKER,
        AGENTS_END_MARKER,
        bootstrap_project_agents_md,
    )

    install(
        scope="project",
        project_dir=tmp_path,
        skill_only=True,
        platform="codex",
    )
    standard = bootstrap_project_agents_md(tmp_path)
    override = tmp_path / "AGENTS.override.md"
    malformed = f"{AGENTS_END_MARKER}\nKeep me.\n{AGENTS_BEGIN_MARKER}\n"
    override.write_text(malformed, encoding="utf-8")

    uninstall(scope="project", project_dir=tmp_path, platform="codex")

    assert not standard.exists()
    assert override.read_text(encoding="utf-8") == malformed
    err = capsys.readouterr().err
    assert str(override) in err
    assert "end marker before" in err


@pytest.mark.integration
def test_install_project_scope_writes_version_stamp(tmp_path: Path) -> None:
    install(scope="project", project_dir=tmp_path)
    version_file = (tmp_path / SKILL_REL).parent / ".dummyindex_version"
    assert version_file.exists()
    assert version_file.read_text(encoding="utf-8").strip()  # non-empty


@pytest.mark.integration
def test_install_copies_companion_markdowns(tmp_path: Path) -> None:
    """SKILL.md references agents/, council/, retrieval/ — they must all install."""
    install(scope="project", project_dir=tmp_path)
    skill_dir = (tmp_path / CODEX_SKILL_REL).parent
    # SKILL.md itself
    assert (skill_dir / "SKILL.md").exists()
    # All three companion subdirs
    for subdir in ("agents", "council", "retrieval"):
        sub = skill_dir / subdir
        assert sub.is_dir(), f"missing {sub}"
        # Each has at least one markdown
        mds = list(sub.glob("*.md"))
        assert mds, f"no markdowns under {sub}"
    # Personas: three role classes (dev + architect + three critics)
    personas = {p.stem for p in (skill_dir / "agents").glob("*.md")}
    assert personas == {
        "architect",
        "dev",
        "critic-database",
        "critic-security",
        "critic-product",
    }


@pytest.mark.integration
def test_install_copies_tokens_command(tmp_path: Path) -> None:
    """The bundled /tokens slash command lands in <scope>/.claude/commands/."""
    from dummyindex.context.installer import COMMANDS_REL

    install(scope="project", project_dir=tmp_path)
    command = tmp_path / COMMANDS_REL / "tokens.md"
    assert command.exists()
    assert "dummyindex usage" in command.read_text(encoding="utf-8")


@pytest.mark.integration
def test_install_and_uninstall_skip_symlinked_commands_directory(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _require_real_symlinks(tmp_path)
    from dummyindex.context.installer import COMMANDS_REL

    external = tmp_path / "external-commands"
    external.mkdir()
    external_token = external / "tokens.md"
    external_token.write_text("external command\n", encoding="utf-8")
    commands_dir = tmp_path / COMMANDS_REL
    commands_dir.parent.mkdir(parents=True)
    commands_dir.symlink_to(external, target_is_directory=True)

    install(scope="project", project_dir=tmp_path, skill_only=True)
    assert "refusing to write through directory symlink" in capsys.readouterr().err

    uninstall(scope="project", project_dir=tmp_path)

    assert commands_dir.is_symlink()
    assert external_token.read_text(encoding="utf-8") == "external command\n"


@pytest.mark.integration
def test_install_preserves_foreign_command_symlink_without_touching_target(
    tmp_path: Path,
) -> None:
    _require_real_symlinks(tmp_path)
    from dummyindex.context.installer import COMMANDS_REL

    commands_dir = tmp_path / COMMANDS_REL
    commands_dir.mkdir(parents=True)
    external = tmp_path / "external-token.md"
    external.write_text("external command\n", encoding="utf-8")
    command = commands_dir / "tokens.md"
    command.symlink_to(external)

    install(scope="project", project_dir=tmp_path, skill_only=True)

    assert command.is_symlink()
    assert command.read_text(encoding="utf-8") == "external command\n"
    assert external.read_text(encoding="utf-8") == "external command\n"


@pytest.mark.integration
def test_uninstall_removes_tokens_command(tmp_path: Path) -> None:
    from dummyindex.context.installer import COMMANDS_REL
    from dummyindex.context.installer import uninstall as uninstall_fn

    install(scope="project", project_dir=tmp_path)
    command = tmp_path / COMMANDS_REL / "tokens.md"
    assert command.exists()  # precondition
    uninstall_fn(scope="project", project_dir=tmp_path)
    assert not command.exists()


@pytest.mark.integration
def test_install_upgrade_preserves_unproven_companion_markdowns(tmp_path: Path) -> None:
    """A stamp cannot authorize wiping an unknown companion on upgrade."""
    install(scope="project", project_dir=tmp_path)
    skill_dir = (tmp_path / CODEX_SKILL_REL).parent
    unknown = skill_dir / "agents" / "personal-reviewer.md"
    unknown.write_text("# my reviewer\n", encoding="utf-8")
    (skill_dir / ".dummyindex_version").write_text("0.1.0", encoding="utf-8")
    install(scope="project", project_dir=tmp_path)
    assert unknown.read_text(encoding="utf-8") == "# my reviewer\n"


@pytest.mark.integration
def test_uninstall_removes_companion_markdowns(tmp_path: Path) -> None:
    install(scope="project", project_dir=tmp_path)
    skill_dir = (tmp_path / CODEX_SKILL_REL).parent
    assert (skill_dir / "agents").is_dir()  # precondition

    from dummyindex.context.installer import uninstall as uninstall_fn

    uninstall_fn(scope="project", project_dir=tmp_path)
    assert not (tmp_path / SKILL_REL).exists()
    # Companion dirs removed too
    for subdir in ("agents", "council", "retrieval"):
        assert not (skill_dir / subdir).exists(), (
            f"{subdir} should have been removed by uninstall"
        )


@pytest.mark.integration
def test_uninstall_project_scope_removes_skill(tmp_path: Path) -> None:
    install(scope="project", project_dir=tmp_path)
    skill_path = tmp_path / SKILL_REL
    assert skill_path.exists()

    uninstall(scope="project", project_dir=tmp_path)
    assert not skill_path.exists()


@pytest.mark.integration
def test_flagless_install_then_flagless_uninstall_leaves_no_trace(
    tmp_path: Path,
) -> None:
    """A flagless `uninstall()` removes what a flagless `install()` wrote; the other
    uninstall tests all pass `platform=`. Families come from `_SIBLING_SKILLS`, never
    a `dummyindex*` glob, which would also catch equip's `dummyindex-verify`."""
    from dummyindex.context.installer.common import _SIBLING_SKILLS
    from dummyindex.context.output.agents_md import (
        AGENTS_BEGIN_MARKER,
        bootstrap_project_agents_md,
    )

    agents_md = tmp_path / "AGENTS.md"
    agents_md.write_text("# Team rules\n\nKeep this.\n", encoding="utf-8")
    bootstrap_project_agents_md(tmp_path)

    install(scope="project", project_dir=tmp_path)  # flagless: platform="both"

    uninstall(scope="project", project_dir=tmp_path)  # flagless: platform="both"

    families = ("dummyindex", *(label for _name, label in _SIBLING_SKILLS))
    for family in families:
        assert not (tmp_path / ".claude" / "skills" / family).exists(), family
        assert not (tmp_path / ".agents" / "skills" / family).exists(), family
    assert not (tmp_path / ".claude" / "commands" / "tokens.md").exists()

    text = agents_md.read_text(encoding="utf-8")
    assert "# Team rules" in text
    assert "Keep this." in text
    assert AGENTS_BEGIN_MARKER not in text


@pytest.mark.integration
def test_flagless_uninstall_preserves_foreign_file_inside_family_dir(
    tmp_path: Path,
) -> None:
    install(scope="project", project_dir=tmp_path)
    sibling_dir = tmp_path / ".agents" / "skills" / "dummyindex-gc"
    foreign = sibling_dir / "notes.txt"
    foreign.write_text("do not touch\n", encoding="utf-8")

    uninstall(scope="project", project_dir=tmp_path)

    assert foreign.read_text(encoding="utf-8") == "do not touch\n"
    assert not (sibling_dir / "SKILL.md").exists()


@pytest.mark.integration
def test_uninstall_accepts_platform_agents_alias_as_codex(tmp_path: Path) -> None:
    """`uninstall()` is called directly too, so it also maps `agents` to `"codex"`."""
    install(scope="project", project_dir=tmp_path, platform="codex")
    skill_path = tmp_path / CODEX_SKILL_REL
    assert skill_path.exists()

    uninstall(scope="project", project_dir=tmp_path, platform="agents")
    assert not skill_path.exists()


@pytest.mark.unit
def test_install_rejects_unknown_scope(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    with pytest.raises(SystemExit) as exc:
        install(scope="bogus", project_dir=tmp_path)
    assert exc.value.code == 1
    assert "must be 'user' or 'project'" in capsys.readouterr().err


@pytest.mark.unit
def test_uninstall_silent_when_nothing_to_remove(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    uninstall(scope="project", project_dir=tmp_path)
    assert "nothing to remove" in capsys.readouterr().out


@pytest.mark.unit
def test_parse_accepts_platform_flag() -> None:
    assert parse_install_args(["--platform", "claude"]) == (
        "user",
        None,
        False,
        False,
        False,
        False,
        "claude",
        None,
        False,
        LinkMode.AUTO,
    )
    assert parse_install_args(["--platform=claude"]) == (
        "user",
        None,
        False,
        False,
        False,
        False,
        "claude",
        None,
        False,
        LinkMode.AUTO,
    )
    assert parse_install_args(["--platform=codex"])[6] == "codex"
    assert parse_install_args(["--platform", "both"])[6] == "both"


@pytest.mark.unit
def test_parse_install_platform_agents_alias_maps_to_codex_token() -> None:
    """The public `agents` spelling normalizes to the existing internal
    `"codex"` token — no internal rename (Wave 1's `normalize_platform_arg`)."""
    assert parse_install_args(["--platform", "agents"])[6] == "codex"
    assert parse_install_args(["--platform=agents"])[6] == "codex"


@pytest.mark.unit
def test_parse_install_platform_codex_alias_warns_once_on_stderr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """`--platform codex` still works (byte-identical alias) but prints the
    deprecation notice at this parse boundary."""
    import dummyindex.context.installer.common as common_module

    monkeypatch.setattr(common_module, "_CODEX_PLATFORM_ALIAS_WARNED", False)

    result = parse_install_args(["--platform", "codex"])

    assert result[6] == "codex"
    err = capsys.readouterr().err
    assert "deprecated" in err
    assert "agents" in err


@pytest.mark.unit
def test_parse_rejects_unknown_platform(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        parse_install_args(["--platform", "cursor"])
    assert exc.value.code == 2
    assert "claude|agents|both" in capsys.readouterr().err


# --- --link / --copy tri-state (spec: symlink-single-source-install)


@pytest.mark.unit
def test_parse_link_flag_resolves_to_strict_link_mode() -> None:
    assert parse_install_args(["--link"])[9] == LinkMode.LINK
    # --link narrows nothing else by itself; platform stays the "both" default.
    assert parse_install_args(["--link"])[6] == "both"


@pytest.mark.unit
def test_parse_copy_flag_resolves_to_copy_mode() -> None:
    assert parse_install_args(["--copy"])[9] == LinkMode.COPY
    assert parse_install_args(["--copy"])[6] == "both"


@pytest.mark.unit
def test_parse_link_and_copy_together_is_a_parse_time_rejection(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc:
        parse_install_args(["--link", "--copy"])
    assert exc.value.code == 2
    assert "pick one" in capsys.readouterr().err


@pytest.mark.unit
def test_parse_link_with_platform_agents_is_a_parse_time_rejection(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """`--link` writes the Claude side, which `--platform agents` lacks, so the pair
    is rejected at parse time (exit 2), before any install runs."""
    with pytest.raises(SystemExit) as exc:
        parse_install_args(["--link", "--platform", "agents"])
    assert exc.value.code == 2
    err = capsys.readouterr().err
    assert "Claude side" in err
    assert "claude or both" in err

    # The deprecated `codex` spelling is the same internal platform token
    # and is rejected the same way.
    with pytest.raises(SystemExit) as exc_codex:
        parse_install_args(["--link", "--platform", "codex"])
    assert exc_codex.value.code == 2


@pytest.mark.unit
@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--scope"], "--scope requires"),
        (["--dir"], "--dir requires"),
        (["--scope", "workspace"], "--scope must be"),
    ],
)
def test_parse_install_rejects_missing_values_and_unknown_scope(
    args: list[str],
    message: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc:
        parse_install_args(args)

    assert exc.value.code == 2
    assert message in capsys.readouterr().err


@pytest.mark.unit
@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--scope", "--platform=codex"], "--scope requires"),
        (["--dir", "--platform=codex"], "--dir requires"),
        (["--platform", "--skill-only"], "--platform requires"),
    ],
)
def test_parse_install_does_not_consume_an_option_as_a_missing_value(
    args: list[str],
    message: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc:
        parse_install_args(args)

    assert exc.value.code == 2
    assert message in capsys.readouterr().err


@pytest.mark.unit
def test_parse_rejects_unknown_flag(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        parse_install_args(["--definitely-not-a-flag"])
    assert exc.value.code == 2
    assert "unknown install argument" in capsys.readouterr().err


@pytest.mark.unit
@pytest.mark.parametrize("flag", ["--help", "-h"])
def test_parse_install_help_prints_usage_and_exits_zero(
    flag: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """Probing `install --help` must print usage and exit 0 — NOT run a full
    install (the 'probing the command IS running it' trap)."""
    with pytest.raises(SystemExit) as exc:
        parse_install_args([flag])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "install" in out.lower()
    assert "--skill-only" in out
    assert "--no-default-plugins   skip all default Claude plugins for this run" in out
    assert "--no-superpowers       compatibility alias for --no-default-plugins" in out
    assert "claude|agents|both" in out
    assert "--dedupe user|project" in out
    assert "--force-downgrade" in out


@pytest.mark.unit
def test_parse_uninstall_accepts_only_uninstall_options(tmp_path: Path) -> None:
    assert parse_uninstall_args([]) == ("user", None, "both")
    assert parse_uninstall_args(
        ["--scope=project", f"--dir={tmp_path}", "--platform=codex"]
    ) == ("project", tmp_path, "codex")


@pytest.mark.unit
def test_parse_uninstall_defaults_platform_to_both() -> None:
    """Flagless uninstall now matches flagless install's default: it removes
    what a flagless install wrote, not just the Claude side."""
    assert parse_uninstall_args([]) == ("user", None, "both")


@pytest.mark.unit
def test_parse_uninstall_platform_claude_narrows_to_claude_only() -> None:
    assert parse_uninstall_args(["--platform", "claude"]) == ("user", None, "claude")


@pytest.mark.unit
def test_parse_uninstall_platform_agents_alias_maps_to_codex_token() -> None:
    assert parse_uninstall_args(["--platform", "agents"]) == ("user", None, "codex")


@pytest.mark.unit
def test_parse_uninstall_platform_codex_alias_warns_once_on_stderr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import dummyindex.context.installer.common as common_module

    monkeypatch.setattr(common_module, "_CODEX_PLATFORM_ALIAS_WARNED", False)

    assert parse_uninstall_args(["--platform", "codex"]) == ("user", None, "codex")
    assert "deprecated" in capsys.readouterr().err


@pytest.mark.unit
def test_parse_uninstall_rejects_unknown_platform(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc:
        parse_uninstall_args(["--platform", "cursor"])
    assert exc.value.code == 2
    assert "claude|agents|both" in capsys.readouterr().err


@pytest.mark.unit
@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--scope", "--platform=codex"], "--scope requires"),
        (["--dir", "--platform=codex"], "--dir requires"),
        (["--platform", "--scope=project"], "--platform requires"),
    ],
)
def test_parse_uninstall_does_not_consume_an_option_as_a_missing_value(
    args: list[str],
    message: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc:
        parse_uninstall_args(args)

    assert exc.value.code == 2
    assert message in capsys.readouterr().err


@pytest.mark.integration
def test_top_level_uninstall_missing_dir_value_does_not_remove_default_skill(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dummyindex import __main__

    fake_home = tmp_path / "home"
    skill_path = fake_home / SKILL_REL
    skill_path.parent.mkdir(parents=True)
    skill_path.write_text("keep me\n", encoding="utf-8")
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    monkeypatch.setattr(
        __main__.sys,
        "argv",
        ["dummyindex", "uninstall", "--dir", "--platform=codex"],
    )

    with pytest.raises(SystemExit) as exc:
        __main__.main()

    assert exc.value.code == 2
    assert skill_path.read_text(encoding="utf-8") == "keep me\n"


@pytest.mark.unit
def test_top_level_install_forwards_link_mode_and_platform_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Guards `__main__.main()`'s unpack of `parse_install_args`'s tuple into
    `install(...)` kwargs: nothing else here catches a tuple-width mismatch."""
    from dummyindex import __main__

    captured: dict[str, object] = {}
    monkeypatch.setattr(__main__, "install", lambda **kw: captured.update(kw))

    monkeypatch.setattr(__main__.sys, "argv", ["dummyindex", "install", "--copy"])
    __main__.main()
    assert captured["link_mode"] is LinkMode.COPY

    captured.clear()
    monkeypatch.setattr(__main__.sys, "argv", ["dummyindex", "install"])
    __main__.main()
    assert captured["platform"] == "both"
    assert captured["link_mode"] is LinkMode.AUTO


@pytest.mark.unit
@pytest.mark.parametrize(
    "install_only_flag",
    [
        "--skill-only",
        "--defaults",
        "--no-onboarding",
        "--no-default-plugins",
        "--no-superpowers",
        "--link",
        "--copy",
    ],
)
def test_parse_uninstall_rejects_install_only_flags(
    install_only_flag: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc:
        parse_uninstall_args([install_only_flag])
    assert exc.value.code == 2
    assert "unknown uninstall argument" in capsys.readouterr().err


@pytest.mark.unit
@pytest.mark.parametrize("flag", ["--help", "-h"])
def test_parse_uninstall_help_is_uninstall_specific(
    flag: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exc:
        parse_uninstall_args([flag])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "usage: dummyindex uninstall" in out
    assert "--skill-only" not in out
    assert "claude|agents|both" in out


@pytest.mark.integration
def test_install_user_scope_uses_home(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Default scope writes to $HOME/.claude/skills/dummyindex/SKILL.md and
    registers in $HOME/.claude/CLAUDE.md."""
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    # A clean cwd (no .git/) keeps auto-init from indexing the test runner's cwd.
    clean_cwd = tmp_path / "cwd"
    clean_cwd.mkdir()
    monkeypatch.chdir(clean_cwd)
    # Path.home() reads HOME on POSIX.
    install(scope="user")

    skill_dst = fake_home / SKILL_REL
    assert skill_dst.exists()
    claude_md = fake_home / ".claude" / "CLAUDE.md"
    assert claude_md.exists()
    assert "dummyindex" in claude_md.read_text(encoding="utf-8")
    out = capsys.readouterr().out
    # A fresh MAIN family links by default ("skill linked -> <family dir>"); a copy
    # fallback still says "skill installed -> <SKILL.md path>". Accept either.
    assert "skill linked" in out or "skill installed" in out
    assert str(skill_dst) in out or str(skill_dst.parent) in out
    # No .git/ in clean_cwd, so auto-init was skipped and the message says so.
    assert "skipped project init" in out


@pytest.mark.integration
def test_install_codex_user_scope_registers_global_agents_md(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    clean_cwd = tmp_path / "cwd"
    clean_cwd.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    monkeypatch.chdir(clean_cwd)

    install(scope="user", skill_only=True, platform="codex")

    assert (fake_home / CODEX_SKILL_REL).exists()
    global_agents = fake_home / ".codex" / "AGENTS.md"
    assert global_agents.exists()
    text = global_agents.read_text(encoding="utf-8")
    assert "dummyindex skill family is installed" in text
    assert ".agents/skills/dummyindex" in text
    assert not (fake_home / ".claude").exists()


@pytest.mark.integration
def test_install_codex_user_scope_honors_codex_home_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    codex_home = tmp_path / "codex-config"
    codex_home.mkdir()
    override = codex_home / "AGENTS.override.md"
    override.write_text("# Global override\n", encoding="utf-8")
    clean_cwd = tmp_path / "cwd"
    clean_cwd.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    monkeypatch.setenv("CODEX_HOME", str(codex_home))
    monkeypatch.chdir(clean_cwd)

    install(scope="user", skill_only=True, platform="codex")

    assert (fake_home / CODEX_SKILL_REL).exists()
    assert "dummyindex skill family is installed" in override.read_text(
        encoding="utf-8"
    )
    assert not (codex_home / "AGENTS.md").exists()
    assert not (fake_home / ".codex").exists()


# --- auto-init
# `install` into a project dir (or cwd) with a `.git/` also builds .context/,
# writes CLAUDE.md and installs the auto-refresh hooks: full setup in one command.


def _make_repo_with_source(target: Path) -> None:
    """Minimal git repo with one Python file: enough for a non-empty `.context/`."""
    target.mkdir(parents=True, exist_ok=True)
    (target / ".git").mkdir()
    # A bare-enough .git/ — build_all only looks for the marker dir; it
    # doesn't run actual git commands during scaffold.
    (target / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (target / "app.py").write_text(
        "def greet(name: str) -> str:\n    return f'hi {name}'\n",
        encoding="utf-8",
    )


@pytest.mark.integration
def test_install_auto_init_runs_when_project_is_git_repo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """`install --scope project --dir <repo>` on a real git repo also builds
    `.context/`, writes CLAUDE.md, and installs the managed hooks."""
    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo)

    # Skill landed in repo's .claude/ as usual.
    assert (repo / SKILL_REL).exists()
    # Auto-init produced .context/.
    assert (repo / ".context").is_dir()
    assert (repo / ".context" / "INDEX.md").exists()
    # Auto-init wrote a project CLAUDE.md.
    project_claude_md = repo / ".claude" / "CLAUDE.md"
    assert project_claude_md.exists()
    # Auto-init installed the managed Claude hooks.
    assert not (repo / ".git" / "hooks" / "post-commit").exists()
    settings = repo / ".claude" / "settings.json"
    assert settings.exists()
    settings_text = settings.read_text(encoding="utf-8")
    assert "DUMMYINDEX_AUTO_REFRESH" in settings_text
    assert "SessionStart" in settings_text
    assert "PostToolUse" not in settings_text

    out = capsys.readouterr().out
    assert ".context/" in out
    assert "hooks" in out


@pytest.mark.integration
def test_install_codex_auto_init_writes_agents_without_claude_integrations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo, platform="codex")

    assert (repo / CODEX_SKILL_REL).exists()
    assert (repo / ".context" / "INDEX.md").exists()
    agents_md = repo / "AGENTS.md"
    assert agents_md.exists()
    text = agents_md.read_text(encoding="utf-8")
    assert "dummyindex-plan" in text
    assert ".context/HOW_TO_USE.md" in text
    assert text.count(ALWAYS_ON_OUTPUT_POLICY) == 1
    assert not (repo / ".claude").exists()


@pytest.mark.integration
def test_install_codex_auto_init_folds_legacy_root_claude_md(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A codex-only auto-init folds a dummyindex-generated legacy root file.

    The full build passes bootstrap=False for codex, so the post-build guarded fold
    is the only chance to consolidate the root file.
    """
    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    (repo / "CLAUDE.md").write_text(
        "# Legacy notes\n\nHand-written house rules that must survive.\n",
        encoding="utf-8",
    )

    install(scope="project", project_dir=repo, platform="codex")

    assert not (repo / "CLAUDE.md").exists()
    canonical = repo / ".claude" / "CLAUDE.md"
    assert canonical.exists()
    text = canonical.read_text(encoding="utf-8")
    assert "Hand-written house rules that must survive." in text
    # Codex guidance is unaffected.
    assert (repo / "AGENTS.md").exists()


@pytest.mark.integration
def test_install_codex_enriched_reinstall_folds_legacy_root_claude_md(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The enriched-preserved branch folds for codex-only reinstalls too.

    Inlines ``_make_enriched_context`` (``tests/context/output/test_claude_md_build.py``):
    the suite has no cross-module test-helper imports.
    """
    from dummyindex.context.build.runner import build_all

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    build_all(repo, out_root=repo, bootstrap=False, dummyindex_version="9.9.9")
    feature_dir = repo / ".context" / "features" / "auth-flow"
    feature_dir.mkdir(parents=True)
    (feature_dir / "feature.json").write_text(
        '{"feature_id": "auth-flow", "confidence": "INFERRED"}\n',
        encoding="utf-8",
    )
    (repo / "CLAUDE.md").write_text(
        "# Legacy notes\n\nEnriched-reinstall content that must survive.\n",
        encoding="utf-8",
    )

    install(scope="project", project_dir=repo, platform="codex")

    assert not (repo / "CLAUDE.md").exists()
    canonical = repo / ".claude" / "CLAUDE.md"
    assert canonical.exists()
    assert "Enriched-reinstall content that must survive." in canonical.read_text(
        encoding="utf-8"
    )


@pytest.mark.integration
def test_uninstall_codex_user_scope_cleans_global_and_owned_auto_init_guidance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    codex_home = tmp_path / "codex-config"
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    monkeypatch.setenv("CODEX_HOME", str(codex_home))
    monkeypatch.chdir(repo)

    install(scope="user", platform="codex")

    global_agents = codex_home / "AGENTS.md"
    project_agents = repo / "AGENTS.md"
    assert global_agents.exists()
    assert project_agents.exists()

    uninstall(scope="user", platform="codex")

    assert not (fake_home / CODEX_SKILL_REL).exists()
    assert not global_agents.exists()
    assert not project_agents.exists()


@pytest.mark.integration
def test_uninstall_codex_user_scope_keeps_guidance_for_project_scope_skill(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dummyindex.context.output.agents_md import (
        AGENTS_BEGIN_MARKER,
        bootstrap_project_agents_md,
    )

    repo = tmp_path / "repo"
    repo.mkdir()
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    codex_home = tmp_path / "codex-config"
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    monkeypatch.setenv("CODEX_HOME", str(codex_home))
    monkeypatch.chdir(repo)

    install(
        scope="project",
        project_dir=repo,
        skill_only=True,
        platform="codex",
    )
    project_agents = bootstrap_project_agents_md(repo)
    install(scope="user", skill_only=True, platform="codex")

    uninstall(scope="user", platform="codex")

    assert (repo / CODEX_SKILL_REL).exists()
    assert project_agents.exists()
    assert AGENTS_BEGIN_MARKER in project_agents.read_text(encoding="utf-8")
    assert not (fake_home / CODEX_SKILL_REL).exists()
    assert not (codex_home / "AGENTS.md").exists()


@pytest.mark.integration
def test_uninstall_user_scope_flagless_removes_owned_auto_init_guidance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The OWNED case: a block stamped `PROJECT_OWNER_USER_AUTO_INIT` is stripped by a
    flagless user-scope uninstall. The NOT-owned pair is
    `test_uninstall_codex_user_scope_keeps_guidance_for_project_scope_skill`."""
    from dummyindex.context.output.agents_md import (
        PROJECT_OWNER_USER_AUTO_INIT,
        bootstrap_project_agents_md,
    )

    repo = tmp_path / "repo"
    repo.mkdir()
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    codex_home = tmp_path / "codex-config"
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    monkeypatch.setenv("CODEX_HOME", str(codex_home))
    monkeypatch.chdir(repo)

    install(scope="project", project_dir=repo, skill_only=True)  # flagless
    project_agents = bootstrap_project_agents_md(
        repo, owner=PROJECT_OWNER_USER_AUTO_INIT
    )
    install(scope="user", skill_only=True)  # flagless: platform="both"

    uninstall(scope="user")  # flagless: platform="both"

    # The block was the file's only content, so removal deletes the file.
    assert not project_agents.exists()
    # User-scope uninstall must not touch the project-scope install.
    assert (repo / CODEX_SKILL_REL).exists()
    assert (repo / SKILL_REL).exists()
    assert not (fake_home / CODEX_SKILL_REL).exists()
    assert not (fake_home / SKILL_REL).exists()
    assert not (codex_home / "AGENTS.md").exists()


@pytest.mark.integration
def test_install_codex_defaults_use_current_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo, platform="codex", defaults=True)

    payload = json.loads(
        (repo / ".context" / "config.json").read_text(encoding="utf-8")
    )
    assert payload["model"] == "current"
    assert payload["auto_refresh_hook"] is False
    assert payload["wired"] == []
    assert payload["default_plugins_enabled"] is None


@pytest.mark.integration
def test_install_both_defaults_use_portable_model_and_claude_hooks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo, platform="both", defaults=True)

    payload = json.loads(
        (repo / ".context" / "config.json").read_text(encoding="utf-8")
    )
    assert payload["model"] == "current"
    assert payload["auto_refresh_hook"] is True
    assert [entry["target"] for entry in payload["wired"]] == list(_DEFAULT_TARGETS)
    assert payload["default_plugins_enabled"] is True


@pytest.mark.unit
def test_default_config_import_oserror_is_not_masked_by_configerror_nameerror(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """An early lazy-import failure must reach the best-effort handler.

    ``ConfigError`` used to be imported inside the guarded block. If an
    earlier import raised, evaluating ``except (OSError, ConfigError)`` raised
    a second ``NameError`` and hid the actionable failure.
    """
    import builtins

    from dummyindex.context.installer.install import _write_default_config

    real_import = builtins.__import__

    def fail_config_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "dummyindex.context.domains.config":
            raise OSError("simulated config import failure")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", fail_config_import)

    _write_default_config(tmp_path)

    assert "skipped (simulated config import failure)" in capsys.readouterr().err


@pytest.mark.integration
def test_stale_enriched_install_prints_gitignore_warning_once(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A stale index in a repo that gitignores .claude/ warns on the upgrading install
    only: the stamp moves, so the next install is no longer stale and stays quiet."""
    from subprocess import CompletedProcess

    from dummyindex.context.build.context_upgrade import GITIGNORE_WARNING
    from dummyindex.context.build.incremental import EnrichedIndexStatus
    from dummyindex.context.build.runner import build_all
    from dummyindex.context.installer.install import _auto_init_project

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    (repo / ".gitignore").write_text(".claude/\n", encoding="utf-8")
    build_all(repo, out_root=repo, bootstrap=False, dummyindex_version="0.0.1")
    monkeypatch.setattr(
        "dummyindex.context.build.enriched_index_status",
        lambda _ctx: EnrichedIndexStatus(enriched=True, desync=False),
    )

    def _check_ignore(root, *args):
        listed = (Path(root) / ".gitignore").read_text(encoding="utf-8")
        ignored = "check-ignore" in args and ".claude/" in listed
        return CompletedProcess(args, 0 if ignored else 1, "", "")

    monkeypatch.setattr("dummyindex.context.git.run_git", _check_ignore)

    assert _auto_init_project(repo, platform="codex") is True
    assert capsys.readouterr().err.count(GITIGNORE_WARNING) == 1

    assert _auto_init_project(repo, platform="codex") is True
    assert GITIGNORE_WARNING not in capsys.readouterr().err


@pytest.mark.unit
def test_default_config_survives_a_requirements_error_on_toml_seed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from dummyindex.context.domains.requirements import RequirementsError
    from dummyindex.context.installer.install import _write_default_config

    (tmp_path / ".context").mkdir()

    def _malformed(*_a, **_k):
        raise RequirementsError("config.toml is malformed")

    monkeypatch.setattr(
        "dummyindex.context.build.context_upgrade.seed_config_toml", _malformed
    )

    _write_default_config(tmp_path)  # must not raise

    assert (
        "config.toml      ->  skipped (config.toml is malformed)"
        in capsys.readouterr().err
    )


@pytest.mark.integration
def test_default_config_seeds_config_toml_on_first_install(tmp_path: Path) -> None:
    """Upgrade runs before config.json exists, so the default writer seeds the toml."""
    from dummyindex.context.installer.install import _write_default_config

    ctx = tmp_path / ".context"
    ctx.mkdir()

    _write_default_config(tmp_path)

    assert (ctx / "config.json").is_file()
    assert (ctx / "config.toml").is_file()


@pytest.mark.integration
def test_default_config_keeps_an_existing_config_toml(tmp_path: Path) -> None:
    from dummyindex.context.installer.install import _write_default_config

    ctx = tmp_path / ".context"
    ctx.mkdir()
    sentinel = "# owned by the user\n"
    (ctx / "config.toml").write_text(sentinel, encoding="utf-8")

    _write_default_config(tmp_path)

    assert (ctx / "config.toml").read_text(encoding="utf-8") == sentinel


@pytest.mark.integration
def test_auto_init_enriched_path_holds_stamp_when_an_upgrade_step_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The enriched refresh must not advance the stamp: a failed equipment step keeps
    the old stamp so the next run still sees the index as stale and retries."""
    from dummyindex.context.build import context_upgrade
    from dummyindex.context.build.incremental import EnrichedIndexStatus
    from dummyindex.context.build.meta import read_meta
    from dummyindex.context.build.runner import build_all
    from dummyindex.context.installer.common import PACKAGE_VERSION
    from dummyindex.context.installer.install import _auto_init_project

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    build_all(repo, out_root=repo, bootstrap=False, dummyindex_version="0.0.1")
    context_dir = repo / ".context"
    monkeypatch.setattr(
        "dummyindex.context.build.enriched_index_status",
        lambda _ctx: EnrichedIndexStatus(enriched=True, desync=False),
    )

    def _broken_equipment(*_a, **_k):
        raise RuntimeError("equipment step broke")

    monkeypatch.setattr(context_upgrade, "_upgrade_equipment", _broken_equipment)

    assert _auto_init_project(repo, platform="codex") is True

    assert read_meta(context_dir / "meta.json").dummyindex_version == "0.0.1"
    assert context_upgrade.is_stale(context_dir, PACKAGE_VERSION) is True


@pytest.mark.integration
def test_auto_init_enriched_path_advances_stamp_when_all_steps_succeed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dummyindex.context.build import context_upgrade
    from dummyindex.context.build.incremental import EnrichedIndexStatus
    from dummyindex.context.build.meta import read_meta
    from dummyindex.context.build.runner import build_all
    from dummyindex.context.installer.common import PACKAGE_VERSION
    from dummyindex.context.installer.install import _auto_init_project

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    build_all(repo, out_root=repo, bootstrap=False, dummyindex_version="0.0.1")
    context_dir = repo / ".context"
    monkeypatch.setattr(
        "dummyindex.context.build.enriched_index_status",
        lambda _ctx: EnrichedIndexStatus(enriched=True, desync=False),
    )

    assert _auto_init_project(repo, platform="codex") is True

    assert read_meta(context_dir / "meta.json").dummyindex_version == PACKAGE_VERSION
    assert context_upgrade.is_stale(context_dir, PACKAGE_VERSION) is False


@pytest.mark.unit
@pytest.mark.parametrize("force_downgrade", [False, True])
def test_auto_init_enriched_refresh_advance_stamp_follows_force_downgrade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, force_downgrade: bool
) -> None:
    from dummyindex.context.build.enriched_refresh import RefreshResult
    from dummyindex.context.build.incremental import EnrichedIndexStatus
    from dummyindex.context.installer.install import _auto_init_project

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    (repo / ".context").mkdir()
    calls: list[dict] = []

    def _refresh(*_a, **kwargs):
        calls.append(kwargs)
        return RefreshResult(context_dir=repo / ".context", written=())

    _spy_upgrade(monkeypatch)
    monkeypatch.setattr(
        "dummyindex.context.build.enriched_index_status",
        lambda _ctx: EnrichedIndexStatus(enriched=True, desync=False),
    )
    monkeypatch.setattr(
        "dummyindex.context.build.refresh_deterministic_artifacts", _refresh
    )

    _auto_init_project(repo, platform="codex", force_downgrade=force_downgrade)

    assert len(calls) == 1
    assert calls[0]["advance_stamp"] is force_downgrade


@pytest.mark.integration
def test_install_auto_init_runs_for_submodule_git_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A submodule's `.git` is a *file* pointing at the superproject's module
    dir, not a directory; auto-init must still fire."""
    superproject = tmp_path / "super"
    module_dir = superproject / ".git" / "modules" / "backend"
    module_dir.mkdir(parents=True)
    submodule = superproject / "backend"
    submodule.mkdir()
    # Submodule pointer file (32-byte-ish), relative to the submodule dir.
    (submodule / ".git").write_text(
        "gitdir: ../.git/modules/backend\n", encoding="utf-8"
    )
    (submodule / "app.py").write_text(
        "def greet(name: str) -> str:\n    return f'hi {name}'\n",
        encoding="utf-8",
    )
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=submodule)

    assert (submodule / SKILL_REL).exists()
    # Auto-init recognised the submodule as a repo and built .context/.
    assert (submodule / ".context").is_dir()
    assert (submodule / ".context" / "INDEX.md").exists()
    out = capsys.readouterr().out
    assert "skipped project init" not in out


@pytest.mark.integration
def test_install_skill_only_skips_auto_init(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`--skill-only` opts out of auto-init even when cwd is a git repo —
    useful for re-running the installer without touching project state."""
    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo, skill_only=True)

    # Skill installed.
    assert (repo / SKILL_REL).exists()
    # But auto-init artifacts did NOT appear.
    assert not (repo / ".context").exists()
    assert not (repo / ".git" / "hooks" / "post-commit").exists()


@pytest.mark.integration
def test_install_no_auto_init_when_not_git_repo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A target directory without `.git/` triggers a friendly skip message,
    not a silent half-install."""
    bare = tmp_path / "bare"
    bare.mkdir()
    (bare / "app.py").write_text("print('hi')\n", encoding="utf-8")
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=bare)

    assert (bare / SKILL_REL).exists()
    assert not (bare / ".context").exists()
    out = capsys.readouterr().out
    assert "skipped project init" in out
    assert "no git repo at" in out


@pytest.mark.integration
def test_install_defaults_writes_config_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """`install --defaults` on a git repo writes .context/config.json defaults.

    Flagless means ``platform="both"``, so the model is the portable ``"current"``
    (``default_config()``'s ``portable_model`` branch), not ``"sonnet"``.
    """
    import json

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo, defaults=True)

    config_path = repo / ".context" / "config.json"
    assert config_path.exists()
    payload = json.loads(config_path.read_text(encoding="utf-8"))
    assert payload["scope"] == "repo"
    assert payload["mode"] == "standard"
    assert payload["model"] == "current"
    assert payload["auto_refresh_hook"] is True
    assert payload["external_docs"] == []
    assert "config.json" in capsys.readouterr().out


@pytest.mark.integration
def test_install_without_defaults_skips_config_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Auto-init alone (no --defaults) must NOT write config.json — onboarding owns it."""
    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo)

    assert (repo / ".context").is_dir()
    assert not (repo / ".context" / "config.json").exists()


@pytest.mark.integration
def test_install_defaults_never_clobbers_existing_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A second `install --defaults` (or one over a hand-written config) must
    leave the existing config.json byte-for-byte unchanged and say so."""
    import json

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    # First install writes the defaults (flagless: portable model "current").
    install(scope="project", project_dir=repo, defaults=True)
    config_path = repo / ".context" / "config.json"
    assert config_path.exists()

    # Hand-edit the config so we can prove it survives a re-run untouched.
    hand_written = config_path.read_text(encoding="utf-8").replace(
        '"current"', '"opus"'
    )
    config_path.write_text(hand_written, encoding="utf-8")
    capsys.readouterr()  # drain output from the first install

    # Second install with --defaults must NOT overwrite it.
    install(scope="project", project_dir=repo, defaults=True)

    assert config_path.read_text(encoding="utf-8") == hand_written
    payload = json.loads(config_path.read_text(encoding="utf-8"))
    assert payload["model"] == "opus"  # the hand-written value, not the default
    assert "kept existing" in capsys.readouterr().out


@pytest.mark.integration
def test_install_no_onboarding_also_writes_config_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """`--no-onboarding` means "non-interactive, use defaults" like `--defaults`, so
    it writes .context/config.json too (flagless: portable model "current")."""
    import json

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo, no_onboarding=True)

    config_path = repo / ".context" / "config.json"
    assert config_path.exists()
    payload = json.loads(config_path.read_text(encoding="utf-8"))
    assert payload["model"] == "current"
    assert "config.json" in capsys.readouterr().out


@pytest.mark.integration
def test_install_migrates_stale_config_in_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A plain re-install (the `/dummyindex-update` path) migrates a pre-v2 config.json
    with legacy `opus-4.7` in place, preserving every user choice."""
    import json

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    # Build the index once, then plant a config last written before the v2
    # schema bump and the opus rename.
    install(scope="project", project_dir=repo, defaults=True)
    config_path = repo / ".context" / "config.json"
    legacy = {
        "schema_version": 1,
        "scope": "repo",
        "scope_path": None,
        "mode": "deep",
        "model": "opus-4.7",
        "auto_refresh_hook": True,
        "external_docs": [],
        "reconcile_exclude": ["*.png"],
        "wire_superpowers": True,
    }
    config_path.write_text(json.dumps(legacy, indent=2) + "\n", encoding="utf-8")
    capsys.readouterr()  # drain first-install output

    # Plain re-install — exactly what `/dummyindex-update` runs.
    install(scope="project", project_dir=repo)

    payload = json.loads(config_path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == CONFIG_SCHEMA_VERSION  # schema migrated
    assert payload["model"] == "opus"  # legacy value migrated
    assert payload["mode"] == "deep"  # choice preserved
    assert payload["reconcile_exclude"] == ["*.png"]  # choice preserved
    assert [entry["target"] for entry in payload["wired"]] == list(_DEFAULT_TARGETS)
    assert payload["default_plugins_enabled"] is True
    assert "config.json" in capsys.readouterr().out  # migration reported


@pytest.mark.integration
def test_install_folds_equipped_plugin_into_wired(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A plain re-install folds an equip plugin from equipment.json into config.wired,
    so a v1→v2 migration never silently drops it from the declared-intent ledger."""
    import json

    from dummyindex.context.domains.equip.enums import (
        EquipmentKind,
        EquipmentSource,
    )
    from dummyindex.context.domains.equip.lifecycle.manifest import write_manifest
    from dummyindex.context.domains.equip.models import (
        EquipmentItem,
        EquipmentManifest,
    )

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo, defaults=True)
    context_dir = repo / ".context"
    # A v1 repo predates config.toml: drop the toml the first install now seeds.
    (context_dir / "config.toml").unlink()

    # An extra plugin in equipment.json plus a stale v1 config unaware of it.
    write_manifest(
        context_dir,
        EquipmentManifest(
            schema_version=4,
            items=(
                EquipmentItem(
                    kind=EquipmentKind.PLUGIN,
                    name="impeccable@impeccable",
                    path=".claude/settings.json",
                    source=EquipmentSource.MARKETPLACE,
                    version="1.0.0",
                ),
            ),
        ),
    )
    config_path = context_dir / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "scope": "repo",
                "scope_path": None,
                "mode": "standard",
                "model": "sonnet",
                "auto_refresh_hook": True,
                "external_docs": [],
                "wire_superpowers": True,
            }
        )
        + "\n",
        encoding="utf-8",
    )

    # Plain re-install — exactly what `/dummyindex-update` runs.
    install(scope="project", project_dir=repo)

    payload = json.loads(config_path.read_text(encoding="utf-8"))
    targets = [e["target"] for e in payload["wired"]]
    assert "impeccable@impeccable" in targets  # equipped plugin survived the update
    assert "superpowers@claude-plugins-official" in targets  # default preserved


@pytest.mark.integration
def test_install_copies_memory_skill(tmp_path: Path) -> None:
    install(scope="project", project_dir=tmp_path, skill_only=True)
    skill = tmp_path / ".claude" / "skills" / "dummyindex-remember" / "SKILL.md"
    assert skill.exists()
    assert "name: dummyindex-remember" in skill.read_text(encoding="utf-8")


@pytest.mark.integration
@pytest.mark.parametrize(
    "skill_label",
    [
        "dummyindex-plan",
        "dummyindex-equip",
        "dummyindex-build",
        "dummyindex-audit",
        "dummyindex-gc",
        "dummyindex-update",
    ],
)
def test_install_copies_sibling_skills(tmp_path: Path, skill_label: str) -> None:
    """Each sibling skill lands in its own top-level dir as a `/`-command."""
    install(scope="project", project_dir=tmp_path, skill_only=True)
    skill = tmp_path / ".claude" / "skills" / skill_label / "SKILL.md"
    assert skill.exists(), f"missing sibling skill {skill_label}"
    body = skill.read_text(encoding="utf-8")
    assert f"name: {skill_label}" in body
    # The __VERSION__ placeholder must be substituted with the package version.
    assert "__VERSION__" not in body


@pytest.mark.integration
def test_install_ships_no_template_files(tmp_path: Path) -> None:
    """*.tmpl templates are package data read package-relative, so installed copies
    would be inert and misleading; real companions (audit's agents/) still ship."""
    install(scope="project", project_dir=tmp_path, skill_only=True)
    skills_root = tmp_path / ".agents" / "skills"
    assert not list(skills_root.rglob("*.tmpl"))
    # equip's templates/ dir must not be created at all (it holds only .tmpl).
    assert not (skills_root / "dummyindex-equip" / "templates").exists()
    # audit's agents/ companion is read from the installed skill dir — ships.
    assert list((skills_root / "dummyindex-audit" / "agents").glob("*.md"))


@pytest.mark.integration
def test_install_preserves_unproven_template_files(tmp_path: Path) -> None:
    stale_dir = tmp_path / ".claude" / "skills" / "dummyindex-equip" / "templates"
    stale_dir.mkdir(parents=True)
    custom = stale_dir / "implementer-agent.md.tmpl"
    custom.write_text("personal template\n", encoding="utf-8")

    with pytest.raises(SystemExit) as exc:
        install(scope="project", project_dir=tmp_path, skill_only=True)
    assert exc.value.code == 1

    assert custom.read_text(encoding="utf-8") == "personal template\n"
    assert not list((tmp_path / ".agents" / "skills").rglob("*.tmpl"))


@pytest.mark.integration
def test_install_update_skill_stamps_version(tmp_path: Path) -> None:
    """/dummyindex-update's banner carries the concrete installed version."""
    from dummyindex.context.installer.common import PACKAGE_VERSION

    install(scope="project", project_dir=tmp_path, skill_only=True)
    skill = tmp_path / ".agents" / "skills" / "dummyindex-update" / "SKILL.md"
    assert f"Installed from dummyindex `{PACKAGE_VERSION}`" in skill.read_text(
        encoding="utf-8"
    )


@pytest.mark.integration
def test_uninstall_removes_update_skill(tmp_path: Path) -> None:
    install(scope="project", project_dir=tmp_path, skill_only=True)
    sib = tmp_path / ".claude" / "skills" / "dummyindex-update"
    assert sib.is_dir()  # precondition
    uninstall(scope="project", project_dir=tmp_path)
    assert not sib.exists()


# --- C1/C6 P0: install must not destroy a curated index


def _curate_index(repo: Path) -> str:
    """Rename the first community feature via the real council op; return the new id."""
    import json

    from dummyindex.context.domains.features import rename_feature

    features_dir = repo / ".context" / "features"
    index = json.loads((features_dir / "INDEX.json").read_text(encoding="utf-8"))
    first_id = index["features"][0]["feature_id"]
    new_id = "auth-core"
    rename_feature(
        features_dir,
        from_id=first_id,
        to_id=new_id,
        new_name="Auth Core",
        new_summary="Curated by the council.",
    )
    return new_id


@pytest.mark.integration
def test_install_auto_init_preserves_enriched_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Re-running install on a curated repo must NOT re-cluster: feature ids
    unchanged, no community-* re-stubbing, hooks + CLAUDE.md intact."""
    import json

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo)  # first build → deterministic index
    new_id = _curate_index(repo)

    features_dir = repo / ".context" / "features"
    index_before = (features_dir / "INDEX.json").read_text(encoding="utf-8")
    meta_before = json.loads(
        (repo / ".context" / "meta.json").read_text(encoding="utf-8")
    )
    capsys.readouterr()  # drain first-install output

    # Re-run install — the curated index must survive.
    install(scope="project", project_dir=repo)

    index_after = (features_dir / "INDEX.json").read_text(encoding="utf-8")
    meta_after = json.loads(
        (repo / ".context" / "meta.json").read_text(encoding="utf-8")
    )
    assert index_after == index_before, "INDEX.json was re-clustered"
    assert (features_dir / new_id).is_dir(), "curated feature dir orphaned"
    # created_at is the index ancestry — a non-destructive refresh must keep it.
    assert meta_after["created_at"] == meta_before["created_at"]
    # Hooks still installed; CLAUDE.md managed block intact.
    settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
    assert "DUMMYINDEX_AUTO_REFRESH" in settings
    assert (repo / ".claude" / "CLAUDE.md").exists()
    out = capsys.readouterr().out
    assert "curated index" in out.lower()


@pytest.mark.integration
def test_install_auto_init_advances_version_on_curated_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The non-destructive install path advances meta.dummyindex_version (so a
    healthy curated repo stops showing a stale stamp) without re-clustering."""
    import json

    from dummyindex.context.installer.common import PACKAGE_VERSION

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo)
    _curate_index(repo)

    # Simulate an old stamp left by a prior CLI version.
    meta_path = repo / ".context" / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["dummyindex_version"] = "0.15.0"
    meta_path.write_text(
        json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    install(scope="project", project_dir=repo)

    meta_after = json.loads(meta_path.read_text(encoding="utf-8"))
    assert meta_after["dummyindex_version"] == PACKAGE_VERSION


_RETIRED_EVALS = FIXTURES_DIR / "retired_equipment_evals"
_CONTEXT_LINE = "  .context/        ->  "


def _seed_retired_equipment_evals(repo: Path) -> str:
    """Seed 7 verbatim v0.36 starter suites + 1 edited suite.

    Returns the edited suite's filename (the one that must be backed up).
    """
    names = sorted(p.name for p in _RETIRED_EVALS.glob("*.suite.json"))
    evals = repo / ".context" / "equipment-evals"
    evals.mkdir(parents=True)
    for name in names[:7]:
        (evals / name).write_bytes((_RETIRED_EVALS / name).read_bytes())
    edited_name = names[7]
    edited = json.loads((_RETIRED_EVALS / edited_name).read_text(encoding="utf-8"))
    edited["cases"][0]["prompt"] += "!"
    (evals / edited_name).write_text(
        json.dumps(edited, indent=2) + "\n", encoding="utf-8"
    )
    return edited_name


@pytest.mark.integration
def test_install_auto_init_reports_retired_path_migration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The curated install refresh retires `.context/equipment-evals/` and says
    so: removed paths capped at 5 + an overflow line, one backed-up line."""
    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo)
    _curate_index(repo)
    edited_name = _seed_retired_equipment_evals(repo)
    capsys.readouterr()  # drain first-install output

    install(scope="project", project_dir=repo)

    out = capsys.readouterr().out
    lines = out.splitlines()
    removed = [line for line in lines if line.startswith(f"{_CONTEXT_LINE}removed ")]
    backed_up = [
        line for line in lines if line.startswith(f"{_CONTEXT_LINE}backed up to ")
    ]
    assert len(removed) == 5
    assert lines.count(f"{_CONTEXT_LINE}… and 3 more removed") == 1
    assert backed_up == [
        f"{_CONTEXT_LINE}backed up to .context/_doc_backups/retired/0.37.0/"
        f"equipment-evals/{edited_name}"
    ]
    assert "warning: migration" not in out
    assert "cache:" not in out
    assert not (repo / ".context" / "equipment-evals").exists()


@pytest.mark.integration
def test_install_auto_init_warns_when_required_refresh_artifact_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A failed symbol-graph write holds the version stamp back, and the
    install says so with the cause and the fix instead of reporting success."""
    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo)
    _curate_index(repo)
    meta_path = repo / ".context" / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["dummyindex_version"] = "0.15.0"
    meta_path.write_text(
        json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    def _boom(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("graph write exploded")

    monkeypatch.setattr("dummyindex.context.build.enriched_refresh.build_graph", _boom)
    capsys.readouterr()  # drain first-install output

    with pytest.warns(UserWarning, match="symbol-graph refresh failed"):
        install(scope="project", project_dir=repo)

    out = capsys.readouterr().out
    assert "version stamp not advanced" in out
    assert "features/symbol-graph.json failed" in out
    assert "graph write exploded" in out
    assert "dummyindex context upgrade" in out
    meta_after = json.loads(meta_path.read_text(encoding="utf-8"))
    assert meta_after["dummyindex_version"] == "0.15.0"


@pytest.mark.integration
def test_install_auto_init_full_builds_deterministic_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Counter-test: a deterministic-only index (no curation) still full-builds
    on re-install — nothing enriched to preserve."""
    import json

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo)
    meta_path = repo / ".context" / "meta.json"
    created_before = json.loads(meta_path.read_text(encoding="utf-8"))["created_at"]

    # No curation, so re-install full-builds.
    install(scope="project", project_dir=repo)
    created_after = json.loads(meta_path.read_text(encoding="utf-8"))["created_at"]
    # created_at may be re-stamped or equal; the proof that the preserved path was
    # skipped is that every feature stays community-*.
    index = json.loads(
        (repo / ".context" / "features" / "INDEX.json").read_text(encoding="utf-8")
    )
    assert all(f["feature_id"].startswith("community-") for f in index["features"])
    assert isinstance(created_after, str) and isinstance(created_before, str)


# --- reviewed default-plugin orchestration


def _plugin_settings(repo: Path) -> dict:
    settings = repo / ".claude" / "settings.json"
    if not settings.exists():
        return {}
    return json.loads(settings.read_text(encoding="utf-8"))


def _enabled_plugins(repo: Path) -> dict:
    return _plugin_settings(repo).get("enabledPlugins", {})


def _plugin_install_targets(calls: list[tuple[str, ...]]) -> list[str]:
    return [argv[3] for argv in calls if argv[:3] == ("claude", "plugin", "install")]


@pytest.mark.integration
@pytest.mark.parametrize("platform", ["claude", "both"])
def test_install_declares_and_materializes_all_defaults_once(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    platform: str,
) -> None:
    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    runner = _RecordingRunner(lambda: capsys.readouterr().out)
    monkeypatch.setattr(default_plugins_module, "default_runner", runner)
    monkeypatch.delenv(SKIP_INSTALL_ENV)

    install(scope="project", project_dir=repo, platform=platform)

    settings = _plugin_settings(repo)
    assert settings["enabledPlugins"] == dict.fromkeys(_DEFAULT_TARGETS, True)
    marketplaces = settings["extraKnownMarketplaces"]
    for plugin in DEFAULT_PLUGINS:
        if plugin.repo is None:
            continue
        assert marketplaces[plugin.marketplace]["source"] == {
            "source": "github",
            "repo": plugin.repo,
        }
        source = plugin.repo
        add_call = (
            "claude",
            "plugin",
            "marketplace",
            "add",
            source,
            "--scope",
            "project",
        )
        install_call = (
            "claude",
            "plugin",
            "install",
            plugin.target,
            "--scope",
            "project",
        )
        assert runner.calls.index(add_call) < runner.calls.index(install_call)

    assert runner.calls.count(("claude", "--version")) == 1
    assert _plugin_install_targets(runner.calls) == list(_DEFAULT_TARGETS)
    before_runner = runner.output_before_first_call or ""
    expected_trust_disclosures = (
        "default plugin trust -> caveman@caveman from "
        "JuliusBrussee/caveman (tracks latest); "
        "reviewed surfaces: skills, commands, SessionStart Node command hook, "
        "UserPromptSubmit Node command hook; runs code: yes; opt out this run "
        "with --no-default-plugins",
        "default plugin trust -> i-have-adhd@i-have-adhd from "
        "ayghri/i-have-adhd (tracks latest); "
        "reviewed surfaces: skill, opt-in SessionStart shell command hook; "
        "runs code: yes; opt out this run with --no-default-plugins",
        "default plugin trust -> ponytail@ponytail from "
        "DietrichGebert/ponytail (tracks latest); "
        "reviewed surfaces: skills, commands, SessionStart Node command hook, "
        "SubagentStart Node command hook, UserPromptSubmit Node command hook, "
        "band UI module with local task ledger; runs code: yes; opt out this run "
        "with --no-default-plugins",
    )
    for disclosure in expected_trust_disclosures:
        assert disclosure in before_runner
    if platform == "both":
        assert (repo / "AGENTS.md").exists()


@pytest.mark.integration
def test_install_codex_only_then_both_transitions_defaults_same_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    runner = _RecordingRunner()
    monkeypatch.setattr(default_plugins_module, "default_runner", runner)
    monkeypatch.delenv(SKIP_INSTALL_ENV)

    install(
        scope="project",
        project_dir=repo,
        platform="codex",
        defaults=True,
    )

    assert runner.calls == []
    assert not (repo / ".claude").exists()
    codex_cfg = read_config(repo / ".context")
    assert codex_cfg is not None
    assert codex_cfg.default_plugins_enabled is None
    assert codex_cfg.wired == ()

    install(scope="project", project_dir=repo, platform="both")

    transitioned = read_config(repo / ".context")
    assert transitioned is not None
    assert transitioned.default_plugins_enabled is True
    assert tuple(entry.target for entry in transitioned.wired) == _DEFAULT_TARGETS
    assert _plugin_settings(repo)["enabledPlugins"] == dict.fromkeys(
        _DEFAULT_TARGETS, True
    )
    assert runner.calls.count(("claude", "--version")) == 1
    assert _plugin_install_targets(runner.calls) == list(_DEFAULT_TARGETS)


@pytest.mark.integration
def test_install_backfills_opted_in_config_before_one_materialization_pass(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    context_dir = repo / ".context"
    custom = WiredEntry(WiredKind.PLUGIN, "custom@team")
    write_config(
        context_dir,
        replace(
            default_config(),
            wired=(default_wired()[0], custom),
            default_plugins_enabled=True,
        ),
    )
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    monkeypatch.setattr(installer_module, "_install_project_hooks", lambda *_: None)
    runner = _RecordingRunner()
    monkeypatch.setattr(default_plugins_module, "default_runner", runner)
    monkeypatch.delenv(SKIP_INSTALL_ENV)

    install(scope="project", project_dir=repo)

    cfg = read_config(context_dir)
    assert cfg is not None
    assert tuple(entry.target for entry in cfg.wired) == (
        _DEFAULT_TARGETS[0],
        custom.target,
        *_DEFAULT_TARGETS[1:],
    )
    assert runner.calls.count(("claude", "--version")) == 1
    assert _plugin_install_targets(runner.calls) == list(_DEFAULT_TARGETS)
    first_calls = tuple(runner.calls)
    first_bytes = (context_dir / "config.json").read_bytes()

    runner.calls.clear()
    install(scope="project", project_dir=repo)

    assert (context_dir / "config.json").read_bytes() == first_bytes
    assert tuple(entry.target for entry in read_config(context_dir).wired) == (
        _DEFAULT_TARGETS[0],
        custom.target,
        *_DEFAULT_TARGETS[1:],
    )
    assert runner.calls.count(("claude", "--version")) == 1
    assert _plugin_install_targets(runner.calls) == list(_DEFAULT_TARGETS)
    assert tuple(runner.calls) == first_calls


@pytest.mark.integration
@pytest.mark.parametrize(
    "opt_out_kw",
    [{"no_default_plugins": True}, {"no_superpowers": True}],
    ids=["canonical", "legacy"],
)
def test_install_one_run_opt_out_is_byte_exact_and_side_effect_free(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    opt_out_kw: dict[str, bool],
) -> None:
    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    context_dir = repo / ".context"
    custom = WiredEntry(WiredKind.PLUGIN, "custom@team")
    write_config(
        context_dir,
        replace(default_config(), wired=(default_wired()[0], custom)),
    )
    config_path = context_dir / "config.json"
    config_before = config_path.read_bytes()
    settings_path = repo / ".claude" / "settings.json"
    settings_path.parent.mkdir(parents=True)
    settings_path.write_text('{"userSetting": true}\n', encoding="utf-8")
    settings_before = settings_path.read_bytes()
    monkeypatch.setattr(installer_module, "_install_project_hooks", lambda *_: None)
    runner = _RecordingRunner()
    monkeypatch.setattr(default_plugins_module, "default_runner", runner)
    monkeypatch.delenv(SKIP_INSTALL_ENV)

    install(scope="project", project_dir=repo, **opt_out_kw)

    assert config_path.read_bytes() == config_before
    assert settings_path.read_bytes() == settings_before
    assert runner.calls == []
    cfg = read_config(context_dir)
    assert cfg is not None
    assert tuple(entry.target for entry in cfg.wired) == (
        _DEFAULT_TARGETS[0],
        custom.target,
    )


@pytest.mark.integration
def test_install_malformed_config_warns_and_mutates_no_defaults(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    config_path = repo / ".context" / "config.json"
    config_path.parent.mkdir(parents=True)
    config_path.write_text("{malformed\n", encoding="utf-8")
    config_before = config_path.read_bytes()
    monkeypatch.setattr(installer_module, "_install_project_hooks", lambda *_: None)
    runner = _RecordingRunner()
    monkeypatch.setattr(default_plugins_module, "default_runner", runner)
    monkeypatch.delenv(SKIP_INSTALL_ENV)

    install(scope="project", project_dir=repo)

    assert config_path.read_bytes() == config_before
    assert not (repo / ".claude" / "settings.json").exists()
    assert runner.calls == []
    assert "skipped defaults" in capsys.readouterr().err


@pytest.mark.integration
def test_install_explicit_default_opt_out_remains_false(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    context_dir = repo / ".context"
    write_config(
        context_dir,
        replace(default_config(), default_plugins_enabled=False),
    )
    config_path = context_dir / "config.json"
    before = config_path.read_bytes()
    monkeypatch.setattr(installer_module, "_install_project_hooks", lambda *_: None)
    runner = _RecordingRunner()
    monkeypatch.setattr(default_plugins_module, "default_runner", runner)
    monkeypatch.delenv(SKIP_INSTALL_ENV)

    install(scope="project", project_dir=repo)

    cfg = read_config(context_dir)
    assert cfg is not None and cfg.default_plugins_enabled is False
    assert config_path.read_bytes() == before
    assert not (repo / ".claude" / "settings.json").exists()
    assert runner.calls == []


# --- user-scope skill registration: sentinel probe
# The idempotency probe keys off the `_SKILL_REGISTRATION` sentinel, NOT the bare
# word "dummyindex": a ~/.claude/CLAUDE.md that only mentions it in prose must
# still get the block appended.

# The unique opening of the `_SKILL_REGISTRATION` bullet that install.py probes for.
_SENTINEL = "**dummyindex** ("


def _user_scope_clean_cwd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Fake HOME plus a clean non-git cwd, so a user-scope `install()` registers
    without firing auto-init. Returns the fake HOME."""
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    clean_cwd = tmp_path / "cwd"
    clean_cwd.mkdir()
    monkeypatch.chdir(clean_cwd)
    return fake_home


@pytest.mark.integration
def test_install_user_scope_appends_block_when_bare_word_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A ~/.claude/CLAUDE.md naming "dummyindex" only in prose still gets the
    registration block: the bare word is NOT the sentinel."""
    fake_home = _user_scope_clean_cwd(tmp_path, monkeypatch)
    claude_md = fake_home / ".claude" / "CLAUDE.md"
    claude_md.parent.mkdir(parents=True, exist_ok=True)
    # User prose mentions dummyindex, but the sentinel is absent.
    seeded = "# My notes\nI use dummyindex sometimes for indexing.\n"
    claude_md.write_text(seeded, encoding="utf-8")
    assert _SENTINEL not in claude_md.read_text(encoding="utf-8")  # precondition

    install(scope="user")

    content = claude_md.read_text(encoding="utf-8")
    # The block was appended (sentinel now present)...
    assert _SENTINEL in content
    # ...and the user's original prose is preserved above it.
    assert "I use dummyindex sometimes for indexing." in content


@pytest.mark.integration
def test_install_user_scope_skips_when_sentinel_present(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When the sentinel is already present, install makes no change and does
    not duplicate the registration block (sentinel appears exactly once)."""
    from dummyindex.context.installer.common import _SKILL_REGISTRATION

    fake_home = _user_scope_clean_cwd(tmp_path, monkeypatch)
    claude_md = fake_home / ".claude" / "CLAUDE.md"
    claude_md.parent.mkdir(parents=True, exist_ok=True)
    seeded = "# My notes\n" + _SKILL_REGISTRATION
    claude_md.write_text(seeded, encoding="utf-8")
    assert seeded.count(_SENTINEL) == 1  # precondition

    install(scope="user")

    content = claude_md.read_text(encoding="utf-8")
    # No duplicate block — sentinel still appears exactly once...
    assert content.count(_SENTINEL) == 1
    # ...and the file is unchanged (no re-append).
    assert content == seeded


@pytest.mark.integration
def test_install_user_scope_idempotent_on_bare_word_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Running install twice on a bare-word file appends the block exactly once:
    the first run appends it, the second sees the sentinel and skips."""
    fake_home = _user_scope_clean_cwd(tmp_path, monkeypatch)
    claude_md = fake_home / ".claude" / "CLAUDE.md"
    claude_md.parent.mkdir(parents=True, exist_ok=True)
    claude_md.write_text(
        "# My notes\nNotes that mention dummyindex.\n", encoding="utf-8"
    )

    install(scope="user")
    after_first = claude_md.read_text(encoding="utf-8")
    assert after_first.count(_SENTINEL) == 1

    install(scope="user")
    after_second = claude_md.read_text(encoding="utf-8")
    # Second run must NOT re-append — sentinel still exactly once...
    assert after_second.count(_SENTINEL) == 1
    # ...and the file is byte-identical to after the first run.
    assert after_second == after_first


@pytest.mark.integration
def test_install_skill_entry_reported_needs_user(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A ``kind: skill`` wired entry is reported needs-user, never auto-wired.

    The init summary prints a ``needs you:`` line on stderr; it never prompts.
    """
    from dataclasses import replace

    from dummyindex.context.default_plugins import WiredEntry, WiredKind
    from dummyindex.context.domains.config import default_config, write_config

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    ctx = repo / ".context"
    ctx.mkdir(parents=True)
    skill = WiredEntry(kind=WiredKind.SKILL, target="some-skill", version=None)
    write_config(ctx, replace(default_config(), wired=(skill,)))
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))

    install(scope="project", project_dir=repo)

    captured = capsys.readouterr()
    assert "needs you: some-skill" in captured.err
    # The skill is never wired into settings.json.
    assert "some-skill" not in _enabled_plugins(repo)


# --- upgrade_project runs once per repo pass (enriched and full-build paths)


def _spy_upgrade(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    """Record every `upgrade_project` call; return the recorded refresh args."""
    from dummyindex.context.build.context_upgrade import UpgradeReport

    refreshes: list[object] = []

    def _fake_upgrade(root: Path, *, package_version: str, refresh, runner):
        refreshes.append(refresh)
        return UpgradeReport(steps=("refresh",), changed=True)

    monkeypatch.setattr(
        "dummyindex.context.build.context_upgrade.upgrade_project", _fake_upgrade
    )
    return refreshes


@pytest.mark.unit
def test_upgrade_step_passes_refresh_result_and_prints_outcome(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dummyindex.context.build.enriched_refresh import RefreshResult
    from dummyindex.context.installer.install import _upgrade_step

    refreshes = _spy_upgrade(monkeypatch)
    refresh = RefreshResult(context_dir=tmp_path / ".context", written=("tree.json",))

    _upgrade_step(tmp_path, refresh)

    assert len(refreshes) == 1 and refreshes[0] is refresh
    assert "upgraded (refresh)" in capsys.readouterr().out


@pytest.mark.unit
def test_upgrade_step_failure_is_a_warning_not_an_error(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dummyindex.context.installer.install import _upgrade_step

    def _boom(*_a: object, **_k: object) -> None:
        raise RuntimeError("lock busy")

    monkeypatch.setattr(
        "dummyindex.context.build.context_upgrade.upgrade_project", _boom
    )

    _upgrade_step(tmp_path, None)  # must not raise

    assert "upgrade warning" in capsys.readouterr().err


@pytest.mark.integration
def test_auto_init_enriched_path_upgrades_once_with_the_refresh_result(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dummyindex.context.build.enriched_refresh import RefreshResult
    from dummyindex.context.build.incremental import EnrichedIndexStatus
    from dummyindex.context.installer.install import _auto_init_project

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    (repo / ".context").mkdir()
    refresh = RefreshResult(context_dir=repo / ".context", written=("tree.json",))
    refreshes = _spy_upgrade(monkeypatch)
    from subprocess import CompletedProcess

    monkeypatch.setattr(
        "dummyindex.context.git.run_git",
        lambda *_a, **_k: CompletedProcess([], 1, "", ""),
    )
    monkeypatch.setattr(
        "dummyindex.context.build.enriched_index_status",
        lambda _ctx: EnrichedIndexStatus(enriched=True, desync=False),
    )
    monkeypatch.setattr(
        "dummyindex.context.build.refresh_deterministic_artifacts",
        lambda *_a, **_k: refresh,
    )

    assert _auto_init_project(repo, platform="codex") is True

    assert len(refreshes) == 1 and refreshes[0] is refresh


@pytest.mark.integration
def test_auto_init_full_build_path_upgrades_once_without_a_second_refresh(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dummyindex.context.build.enriched_refresh import RefreshResult
    from dummyindex.context.installer.install import _auto_init_project

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    refreshes = _spy_upgrade(monkeypatch)
    from subprocess import CompletedProcess

    monkeypatch.setattr(
        "dummyindex.context.git.run_git",
        lambda *_a, **_k: CompletedProcess([], 1, "", ""),
    )

    assert _auto_init_project(repo, platform="codex") is True

    assert len(refreshes) == 1
    assert isinstance(refreshes[0], RefreshResult)
    assert refreshes[0].written == () and refreshes[0].failed == ()


@pytest.mark.integration
def test_auto_init_leaves_unequipped_repo_without_equipment_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The real upgrade on an unequipped repo never creates equipment.json."""
    import subprocess

    from dummyindex.context.domains.equip import EQUIPMENT_REL
    from dummyindex.context.installer.install import _auto_init_project

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    monkeypatch.setattr(
        "dummyindex.context.git.run_git",
        lambda *_a, **_k: subprocess.CompletedProcess([], 1, "", ""),
    )

    _auto_init_project(repo, platform="codex")

    assert not (repo / ".context" / EQUIPMENT_REL).exists()


# --- user-scope Claude install: requirements hooks only, in the config dir


@pytest.mark.unit
def test_user_scope_requirements_hooks_land_in_claude_config_dir_only(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dummyindex.context.installer.install.orchestrate import (
        _install_user_requirements_hooks,
    )

    config_dir = tmp_path / "claude-config"
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(config_dir))
    home_claude = Path.home() / ".claude" / "settings.json"

    _install_user_requirements_hooks()

    settings = (config_dir / "settings.json").read_text(encoding="utf-8")
    assert "UserPromptSubmit" in settings and "SessionStart" in settings
    assert not home_claude.exists()
    assert "requirements" in capsys.readouterr().out


@pytest.mark.unit
def test_user_scope_claude_skill_only_writes_requirements_hooks_to_config_dir(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """User-scope Claude install writes only the requirements hooks into the config dir."""
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("USERPROFILE", str(fake_home))
    config_dir = tmp_path / "claude-config"
    config_dir.mkdir()
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(config_dir))
    clean_cwd = tmp_path / "cwd"
    clean_cwd.mkdir()
    monkeypatch.chdir(clean_cwd)

    install(scope="user", platform="claude", skill_only=True)

    settings = json.loads((config_dir / "settings.json").read_text(encoding="utf-8"))
    assert set(settings) == {"hooks"}
    assert set(settings["hooks"]) == {"UserPromptSubmit", "SessionStart"}
    commands = [
        hook["command"]
        for entries in settings["hooks"].values()
        for entry in entries
        for hook in entry["hooks"]
    ]
    assert commands and all("DUMMYINDEX_REQUIREMENTS" in c for c in commands)
    assert not (fake_home / ".claude" / "settings.json").exists()


@pytest.mark.integration
def test_agents_install_refreshes_shared_capabilities_without_native_setup(tmp_path):
    import dataclasses

    from dummyindex.context.cli.equip import run as equip
    from dummyindex.context.domains.equip import (
        content_hash,
        read_manifest,
        write_manifest,
    )
    from dummyindex.context.shared.atomic_io import write_text_atomic

    repo = tmp_path / "repo"
    _make_repo_with_source(repo)
    (repo / ".context").mkdir(exist_ok=True)
    assert equip(["apply", "--root", str(repo)]) == 0
    manifest = read_manifest(repo / ".context")
    item = next(item for item in manifest.items if item.name == "repo-reviewer")
    target = repo / item.path
    old_body = target.read_text(encoding="utf-8") + "\nold generated guidance\n"
    write_text_atomic(target, old_body)
    old = dataclasses.replace(item, origin_hash=content_hash(old_body), version="1.0.0")
    write_manifest(
        repo / ".context",
        dataclasses.replace(
            manifest,
            items=tuple(
                old if record.name == item.name else record for record in manifest.items
            ),
        ),
    )

    install(scope="project", project_dir=repo, platform="codex")

    current = next(
        item
        for item in read_manifest(repo / ".context").items
        if item.name == "repo-reviewer"
    )
    assert "old generated guidance" not in target.read_text(encoding="utf-8")
    assert current.version == "1.1.0"
    assert current.origin_hash == content_hash(target.read_text(encoding="utf-8"))
    assert current.project_binding["stack"] == "python"
    assert not (repo / ".claude").exists()


def test_finish_full_build_runs_upgrade_step_with_built_refresh(tmp_path):
    from dummyindex.context.installer.install import project_init

    seen = []
    original = project_init._upgrade_step
    project_init._upgrade_step = lambda root, refresh: seen.append((root, refresh))
    try:
        project_init.finish_full_build(tmp_path)
    finally:
        project_init._upgrade_step = original
    assert len(seen) == 1
    root, refresh = seen[0]
    assert root == tmp_path
    assert refresh.context_dir == tmp_path / ".context"
