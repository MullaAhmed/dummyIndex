"""Tests for the GENERATED specialist family — templates keyed by capability.

A specialist (db / security / performance / docs / search) is a generated agent
grounded in ``.context/`` and hash-baselined like the core four. Every template
is generated on each pass; a capability with no template (frontend) adopts the
registry's *Frontend Developer* manifest-only instead.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dummyindex.context.cli.equip import project_slug
from dummyindex.context.cli.equip import run as run_equip
from dummyindex.context.domains.dev_pick import SubagentType
from dummyindex.context.domains.equip import (
    Capability,
    EquipmentKind,
    render_generated_set,
)
from dummyindex.context.domains.equip.enums import EquipmentScope, RequestedBy
from dummyindex.context.domains.equip.generate.adopt import resolve_coverage
from dummyindex.context.domains.equip.generate.catalog import build_catalog
from dummyindex.context.domains.equip.generate.fresh import (
    specialist_caps_from_manifest,
)
from dummyindex.context.domains.equip.generate.proposal import capabilities_from_text
from dummyindex.context.domains.equip.generate.specialists import (
    ALWAYS_ON_CAPABILITIES,
    EVIDENCE_GATED_CAPABILITIES,
    SPECIALIST_TEMPLATES,
    specialist_spec,
    templated_capabilities,
)
from dummyindex.context.domains.equip.models import (
    GENERATED_SENTINEL,
    EquipmentItem,
    EquipmentManifest,
    EquipmentSource,
    StackProfile,
)
from dummyindex.context.domains.preflight.models import PreflightReport, SettingsState


def _report(*, project_agents: tuple[str, ...] = ()) -> PreflightReport:
    return PreflightReport(
        project_root="/tmp/x",
        is_git_repo=True,
        git_clean=True,
        settings=SettingsState(
            exists=False,
            parseable=True,
            user_hook_events=(),
            dummyindex_hook_present=False,
        ),
        rule_files=(),
        project_agents=project_agents,
        claude_md_exists=False,
        claude_md_has_managed_block=False,
    )


# Baseline specialists (security / performance / docs) on every non-generic stack;
# db / search only on evidence, an explicit ask, or a proposal. Frontend / api /
# migration / ci are signal-gated. This test profile carries no db/search signal.
_ALWAYS_ON = ALWAYS_ON_CAPABILITIES
_EVIDENCE_GATED = EVIDENCE_GATED_CAPABILITIES


_API_PAIR = 2  # FastAPI evidences api: procedure + domain


def _profile() -> StackProfile:
    return StackProfile(label="python", frameworks=("FastAPI",))


# --- the registry


@pytest.mark.unit
def test_database_and_security_have_templates() -> None:
    templated = templated_capabilities()
    assert Capability.DATABASE in templated
    assert Capability.SECURITY in templated


@pytest.mark.unit
def test_registry_is_immutable() -> None:
    with pytest.raises(TypeError):
        SPECIALIST_TEMPLATES["frontend"] = SPECIALIST_TEMPLATES[Capability.DATABASE]  # type: ignore[index]


@pytest.mark.unit
def test_new_capabilities_have_procedure_and_domain_templates() -> None:
    for cap in (
        Capability.FRONTEND,
        Capability.API,
        Capability.MIGRATION,
        Capability.CI,
    ):
        assert cap in templated_capabilities()
        dims = sorted(
            t.dimension for t in SPECIALIST_TEMPLATES.values() if t.capability == cap
        )
        assert dims == ["domain", "procedure"], cap
    # Legacy specialists stay single-template with no dimension.
    assert SPECIALIST_TEMPLATES[Capability.DATABASE].dimension is None


@pytest.mark.unit
def test_every_template_targets_a_shared_capability_file() -> None:
    for cap, tmpl in SPECIALIST_TEMPLATES.items():
        spec = specialist_spec(cap, label="python", proj="backend")
        assert spec.kind is EquipmentKind.AGENT
        assert spec.rel_path == f".context/equipment/{spec.name}.md"
        assert spec.name.startswith("backend-")
        assert tmpl.capability in spec.capabilities
        assert spec.dimension == tmpl.dimension
        assert spec.template == tmpl.template
        assert spec.grounding_docs  # every specialist grounds in named .context docs


@pytest.mark.unit
def test_specialist_name_is_proj_scoped_and_deterministic() -> None:
    # NAME determinism is the one invariant refresh/reset rely on.
    a = specialist_spec(Capability.DATABASE, label="python", proj="backend")
    b = specialist_spec(Capability.DATABASE, label="python", proj="backend")
    assert a.name == b.name == "backend-db-specialist"


# --- coverage precedence: project-agent > template > registry


@pytest.mark.unit
def test_proposal_database_generates_specialist_not_adopts() -> None:
    coverage = resolve_coverage(
        preflight=_report(),
        proposal_capabilities=(Capability.DATABASE,),
        templated_capabilities=templated_capabilities(),
    )
    assert Capability.DATABASE in coverage.generate_capabilities
    assert coverage.adopt == ()  # no manifest-only Data Engineer pointer


@pytest.mark.unit
def test_proposal_frontend_adopts_registry_when_no_template() -> None:
    coverage = resolve_coverage(
        preflight=_report(),
        proposal_capabilities=(Capability.FRONTEND,),
        templated_capabilities=templated_capabilities() - {Capability.FRONTEND},
    )
    assert coverage.generate_capabilities == ()
    assert [a.subagent_type for a in coverage.adopt] == [SubagentType.FRONTEND.value]


@pytest.mark.unit
def test_existing_project_agent_preferred_over_generation() -> None:
    # A capability the user already covers is not a gap → adopt their agent,
    # do not generate a redundant specialist.
    coverage = resolve_coverage(
        preflight=_report(project_agents=("db-helper",)),
        proposal_capabilities=(Capability.DATABASE,),
        templated_capabilities=templated_capabilities(),
    )
    assert coverage.generate_capabilities == ()
    assert [a.subagent_type for a in coverage.adopt] == ["db-helper"]


@pytest.mark.unit
def test_forced_specialist_generates_even_with_project_agent() -> None:
    # An explicit `add-specialist` request forces a generated, editable file
    # regardless of any existing project agent.
    coverage = resolve_coverage(
        preflight=_report(project_agents=("db-helper",)),
        forced_capabilities=(Capability.DATABASE,),
        templated_capabilities=templated_capabilities(),
    )
    assert Capability.DATABASE in coverage.generate_capabilities
    assert coverage.adopt == ()


@pytest.mark.unit
def test_forced_untemplated_capability_is_dropped() -> None:
    # frontend has no template, so forcing it generates nothing here; the CLI
    # validates explicit asks.
    coverage = resolve_coverage(
        preflight=_report(),
        forced_capabilities=(Capability.FRONTEND,),
        templated_capabilities=templated_capabilities() - {Capability.FRONTEND},
    )
    assert coverage.generate_capabilities == ()
    assert coverage.adopt == ()


# --- catalog integration


@pytest.mark.unit
def test_catalog_generates_security_specialist_for_proposal() -> None:
    decision = build_catalog(
        profile=_profile(),
        conventions=(),
        preflight=_report(),
        proj="backend",
        proposal_capabilities=(Capability.SECURITY,),
    )
    names = {g.name for g in decision.generate}
    assert "backend-security-specialist" in names
    # Specialists are always generated, so naming SECURITY in a proposal adds
    # nothing: the set stays the core four plus one file per template.
    assert len(decision.generate) == 4 + len(_ALWAYS_ON) + _API_PAIR
    assert decision.adopt == ()


@pytest.mark.unit
def test_catalog_forced_specialist_appends_one_agent() -> None:
    decision = build_catalog(
        profile=_profile(),
        conventions=(),
        preflight=_report(),
        proj="backend",
        forced_specialist_capabilities=(Capability.DATABASE,),
    )
    names = {g.name for g in decision.generate}
    assert "backend-db-specialist" in names
    assert len(decision.generate) == 4 + len(_ALWAYS_ON) + _API_PAIR + 1
    # A forced capability is generated once, and it leads the specialist order
    # so its hash-baselined identity is stable across re-applies.
    db = [g for g in decision.generate if g.name == "backend-db-specialist"]
    assert len(db) == 1
    specialists = [g for g in decision.generate if "specialist" in g.name]
    assert specialists[0].name == "backend-db-specialist"


@pytest.mark.unit
@pytest.mark.parametrize("capability", sorted(SPECIALIST_TEMPLATES))
def test_every_specialist_renders_frontmatter_first_and_grounded(
    capability: str,
) -> None:
    spec = specialist_spec(capability, label="python", proj="backend")
    base = (".context/HOW_TO_USE.md", ".context/conventions/naming.md")
    rendered = render_generated_set(
        profile=_profile(),
        specs=(spec,),
        conventions=(".context/conventions/naming.md",),
        grounding=base,
        proj="backend",
    )
    item, rel_path, content = rendered[0]
    # frontmatter-first (Claude Code discovers the agent only when `---` leads),
    # the never-clobber sentinel sits just after it, and no slot was left dangling.
    assert content.startswith("---")
    assert GENERATED_SENTINEL in content
    assert "{{" not in content
    # the one invariant the lifecycle relies on: name == subagent_type == stem.
    assert item.subagent_type == item.name
    assert item.version == "1.0.0"
    assert item.origin_hash and item.origin_hash.startswith("sha256:")
    # grounded_in = base ∪ the specialist's capability docs (base always present).
    assert ".context/HOW_TO_USE.md" in item.grounded_in
    for doc in SPECIALIST_TEMPLATES[capability].grounding_docs:
        assert doc in item.grounded_in


@pytest.mark.unit
def test_catalog_bare_pass_is_core_four_plus_every_specialist() -> None:
    """No opt-in anywhere: a bare pass generates the core four, every
    undimensioned specialist, and the dimensioned ones the stack evidences
    (FastAPI -> api only)."""
    decision = build_catalog(
        profile=_profile(),
        conventions=(),
        preflight=_report(),
        proj="backend",
    )
    names = {g.name for g in decision.generate}
    assert len(decision.generate) == 4 + len(_ALWAYS_ON) + _API_PAIR
    for template in SPECIALIST_TEMPLATES.values():
        expected = template.capability in _ALWAYS_ON or template.capability == "api"
        assert (f"backend-{template.name_suffix}" in names) is expected
    assert decision.adopt == ()


# --- CLI: add-specialist full lifecycle (acceptance)


def _python_project(tmp_path: Path) -> Path:
    context_dir = tmp_path / ".context"
    (context_dir / "map").mkdir(parents=True, exist_ok=True)
    (context_dir / "map" / "files.json").write_text(
        json.dumps({"files": [{"path": "app.py", "language": "python"}]}),
        encoding="utf-8",
    )
    (context_dir / "conventions").mkdir(parents=True, exist_ok=True)
    (context_dir / "conventions" / "data-access.md").write_text(
        "# data access\n", encoding="utf-8"
    )
    (tmp_path / "pyproject.toml").write_text(
        '[tool.ruff]\n[project]\ndependencies = ["asyncpg", "supabase"]\n',
        encoding="utf-8",
    )
    return tmp_path


def _status(root: Path, capsys) -> dict[str, tuple[str, str]]:
    capsys.readouterr()
    assert run_equip(["status", "--root", str(root), "--json"]) == 0
    items = json.loads(capsys.readouterr().out)["items"]
    return {i["name"]: (i["state"], i["version"]) for i in items}


@pytest.mark.integration
def test_add_specialist_database_full_lifecycle(tmp_path: Path, capsys) -> None:
    root = _python_project(tmp_path)
    proj = project_slug(root)
    name = f"{proj}-db-specialist"
    agent = root / ".context" / "equipment" / f"{name}.md"

    # --- add-specialist writes a grounded, marked, hash-tracked file
    assert run_equip(["add-specialist", "database", "--root", str(root)]) == 0
    assert agent.is_file()
    text = agent.read_text(encoding="utf-8")
    assert GENERATED_SENTINEL in text
    assert ".context/conventions/data-access.md" in text or "data-access.md" in text

    data = json.loads(
        (root / ".context" / "equipment.json").read_text(encoding="utf-8")
    )
    spec = next(i for i in data["items"] if i["name"] == name)
    assert spec["source"] == "generated"
    assert spec["subagent_type"] == name
    assert spec["version"] == "1.0.0"
    assert spec["origin_hash"].startswith("sha256:")
    assert ".context/HOW_TO_USE.md" in spec["grounded_in"]

    # status lists it as pristine, exactly like the core four
    assert _status(root, capsys)[name] == ("pristine", "1.0.0")

    # --- hand-edit (append, keeps every invariant) → CUSTOMIZED
    # An append keeps every canary invariant, so the verdict is CUSTOMIZED, not
    # USER_MODIFIED; both are user-owned and handled identically downstream.
    agent.write_text(text + "\n<!-- HAND EDIT -->\n", encoding="utf-8")
    assert _status(root, capsys)[name][0] == "customized"

    # --- refresh skips it; uninstall would keep it; plain re-apply preserves
    capsys.readouterr()
    assert run_equip(["refresh", "--root", str(root)]) == 0
    assert "<!-- HAND EDIT -->" in agent.read_text(encoding="utf-8")

    # a plain `equip` (no --specialist) must NOT drop the already-applied one
    capsys.readouterr()
    assert run_equip(["apply", str(root)]) == 0
    data = json.loads(
        (root / ".context" / "equipment.json").read_text(encoding="utf-8")
    )
    assert name in {i["name"] for i in data["items"]}
    assert "<!-- HAND EDIT -->" in agent.read_text(encoding="utf-8")  # still preserved

    # --- reset restores the pristine render
    capsys.readouterr()
    assert run_equip(["reset", name, "--root", str(root)]) == 0
    restored = agent.read_text(encoding="utf-8")
    assert "<!-- HAND EDIT -->" not in restored
    assert GENERATED_SENTINEL in restored
    assert _status(root, capsys)[name][0] == "pristine"

    # --- uninstall removes the now-pristine specialist (ours)
    capsys.readouterr()
    assert run_equip(["uninstall", "--root", str(root)]) == 0
    assert not agent.is_file()


# --- capability-gap detection: RLS / tenant-isolation surfaces security


@pytest.mark.unit
def test_rls_and_tenant_isolation_surface_security_without_the_word() -> None:
    # RLS / tenant isolation must surface SECURITY without the literal word.
    caps = capabilities_from_text(
        "Enforce RLS on every table. Add tenant isolation so one tenant cannot "
        "read another's rows. Apply RBAC to admin routes."
    )
    assert Capability.SECURITY in caps


@pytest.mark.unit
def test_existing_security_signals_still_match() -> None:
    # Whole-word "security" and the "auth" prefix must keep matching.
    assert Capability.SECURITY in capabilities_from_text("run get_advisors security")
    assert Capability.SECURITY in capabilities_from_text("add row-level security")
    assert Capability.SECURITY in capabilities_from_text("wire up authorization")


@pytest.mark.integration
def test_migration_proposal_with_rls_criticals_yields_security_specialist(
    tmp_path: Path,
) -> None:
    # A migration plan whose criticals are RLS / tenant isolation (no literal
    # "security") yields BOTH a db and a security specialist.
    root = _python_project(tmp_path)
    prop = root / ".context" / "proposals" / "brand-centric-migration"
    prop.mkdir(parents=True)
    (prop / "plan.md").write_text(
        "# Brand-centric migration\n\n"
        "Add a SQL migration introducing a `brand` table and per-brand data.\n",
        encoding="utf-8",
    )
    (prop / "checklist.md").write_text(
        "- [ ] write the migration\n"
        "- [ ] enforce RLS so each tenant only sees its own brand\n"
        "- [ ] verify tenant isolation across brands\n",
        encoding="utf-8",
    )
    assert (
        run_equip(["apply", str(root), "--for-proposal", "brand-centric-migration"])
        == 0
    )
    proj = project_slug(root)
    agents = root / ".context" / "equipment"
    assert (agents / f"{proj}-db-specialist.md").is_file()
    assert (agents / f"{proj}-security-specialist.md").is_file()


@pytest.mark.integration
def test_patch_specialist_then_carry_forward_keeps_evolution(
    tmp_path: Path, capsys
) -> None:
    # Unlike the core four, a specialist reaches the evolved-and-kept branch via
    # manifest carry-forward: patch to 1.0.1, then a plain re-apply must KEEP it
    # rather than regenerate 1.0.0.
    root = _python_project(tmp_path)
    proj = project_slug(root)
    name = f"{proj}-db-specialist"
    agent = root / ".context" / "equipment" / f"{name}.md"
    assert run_equip(["add-specialist", "database", "--root", str(root)]) == 0

    old = "## Guardrails"
    assert old in agent.read_text(encoding="utf-8")
    patch_file = root / "patch.json"
    patch_file.write_text(
        json.dumps(
            {"old": old, "new": old + "\n\n<!-- learned: always ship a rollback -->"}
        ),
        encoding="utf-8",
    )
    assert (
        run_equip(
            [
                "patch",
                "--item",
                name,
                "--from-file",
                str(patch_file),
                "--root",
                str(root),
            ]
        )
        == 0
    )
    assert "learned: always ship a rollback" in agent.read_text(encoding="utf-8")
    assert _status(root, capsys)[name] == (
        "pristine",
        "1.0.1",
    )  # patch-bumped, stays ours

    # plain re-apply: the sanctioned patch survives (evolved item kept), no regress
    capsys.readouterr()
    assert run_equip(["apply", str(root)]) == 0
    assert "learned: always ship a rollback" in agent.read_text(encoding="utf-8")
    assert _status(root, capsys)[name] == ("pristine", "1.0.1")


@pytest.mark.integration
def test_specialist_never_clobbers_foreign_user_file(tmp_path: Path) -> None:
    # Never-clobber: an unrecorded user file at the specialist's path has no
    # sentinel, so it is skipped and never recorded in the manifest.
    root = _python_project(tmp_path)
    proj = project_slug(root)
    agent = root / ".context" / "equipment" / f"{proj}-db-specialist.md"
    agent.parent.mkdir(parents=True, exist_ok=True)
    original = "# MY hand-written db agent — do not touch\n"
    agent.write_text(original, encoding="utf-8")

    assert run_equip(["add-specialist", "database", "--root", str(root)]) == 0
    assert agent.read_text(encoding="utf-8") == original  # untouched
    data = json.loads(
        (root / ".context" / "equipment.json").read_text(encoding="utf-8")
    )
    assert f"{proj}-db-specialist" not in {i["name"] for i in data["items"]}


@pytest.mark.integration
def test_uninstall_keeps_user_modified_specialist(tmp_path: Path, capsys) -> None:
    # A hand-edited specialist (CUSTOMIZED, still user-owned) survives uninstall,
    # like a hand-edited core tool.
    root = _python_project(tmp_path)
    proj = project_slug(root)
    agent = root / ".context" / "equipment" / f"{proj}-security-specialist.md"
    assert run_equip(["add-specialist", "security", "--root", str(root)]) == 0
    agent.write_text(
        agent.read_text(encoding="utf-8") + "\n<!-- MINE -->\n", encoding="utf-8"
    )
    assert _status(root, capsys)[f"{proj}-security-specialist"][0] == "customized"
    capsys.readouterr()
    assert run_equip(["uninstall", "--root", str(root)]) == 0
    assert agent.is_file()  # kept
    assert "<!-- MINE -->" in agent.read_text(encoding="utf-8")


@pytest.mark.integration
def test_apply_specialist_flag_generates_file(tmp_path: Path) -> None:
    # The `--specialist C` flag on `apply` is the other entry to generation
    # (distinct from the `add-specialist` verb); both go through `_run_apply`.
    root = _python_project(tmp_path)
    assert run_equip(["apply", str(root), "--specialist", "security"]) == 0
    proj = project_slug(root)
    assert (
        root / ".context" / "equipment" / f"{proj}-security-specialist.md"
    ).is_file()


@pytest.mark.integration
def test_apply_specialist_flag_unknown_exits_2(tmp_path: Path, capsys) -> None:
    root = _python_project(tmp_path)
    assert run_equip(["apply", str(root), "--specialist", "nonsense"]) == 2
    assert "no generated-specialist template" in capsys.readouterr().err


@pytest.mark.integration
def test_add_specialist_unknown_capability_exits_2(tmp_path: Path, capsys) -> None:
    root = _python_project(tmp_path)
    assert run_equip(["add-specialist", "nonsense", "--root", str(root)]) == 2
    err = capsys.readouterr().err
    assert "no generated-specialist template" in err
    assert "database" in err  # lists the available ones


@pytest.mark.integration
def test_existing_four_core_repo_unaffected_by_specialist_feature(
    tmp_path: Path, capsys
) -> None:
    # The first pass generates every specialist; a re-apply neither adds nor
    # drops one.
    root = _python_project(tmp_path)
    assert run_equip(["apply", str(root)]) == 0
    before = set(_status(root, capsys))
    assert run_equip(["apply", str(root)]) == 0  # re-apply
    after = set(_status(root, capsys))
    assert before == after
    suffixes = ("-specialist", "-procedure", "-domain")
    # baseline + the db the fixture's pyproject evidences (asyncpg / supabase)
    assert sum(n.endswith(suffixes) for n in after) == len(_ALWAYS_ON) + 1


# --- grounded_in audit trail: only paths that exist are recorded


@pytest.mark.integration
def test_specialist_grounded_in_filtered_to_existing_docs(
    tmp_path: Path, capsys
) -> None:
    # grounded_in cites only grounding docs that exist in this repo.
    root = _python_project(tmp_path)
    (root / ".context" / "docs").mkdir(parents=True, exist_ok=True)
    (root / ".context" / "docs" / "DECISIONS.md").write_text(
        "# decisions\n", encoding="utf-8"
    )
    assert run_equip(["add-specialist", "security", "--root", str(root)]) == 0
    data = json.loads(
        (root / ".context" / "equipment.json").read_text(encoding="utf-8")
    )
    proj = project_slug(root)
    spec = next(i for i in data["items"] if i["name"] == f"{proj}-security-specialist")
    grounded = spec["grounded_in"]
    assert ".context/docs/DECISIONS.md" in grounded
    assert ".context/conventions/auth.md" not in grounded  # does not exist
    assert ".context/conventions/security.md" not in grounded  # does not exist
    assert ".context/DECISIONS.md" not in grounded  # does not exist
    # capability docs that DO exist are kept
    assert ".context/HOW_TO_USE.md" in grounded  # universal base, always cited


@pytest.mark.integration
def test_grounding_filter_never_shifts_origin_hash(tmp_path: Path) -> None:
    # grounded_in is metadata-only: the same render with and without an extra
    # grounding doc on disk must produce the identical origin hash.
    root_a = _python_project(tmp_path / "a" / "proj")
    root_b = _python_project(tmp_path / "b" / "proj")  # same slug, different docs
    (root_b / ".context" / "docs").mkdir(parents=True, exist_ok=True)
    (root_b / ".context" / "docs" / "DECISIONS.md").write_text(
        "# d\n", encoding="utf-8"
    )
    assert run_equip(["add-specialist", "database", "--root", str(root_a)]) == 0
    assert run_equip(["add-specialist", "database", "--root", str(root_b)]) == 0

    def _hash(root: Path) -> str:
        data = json.loads(
            (root / ".context" / "equipment.json").read_text(encoding="utf-8")
        )
        proj = project_slug(root)
        return next(i for i in data["items"] if i["name"] == f"{proj}-db-specialist")[
            "origin_hash"
        ]

    assert _hash(root_a) == _hash(root_b)


@pytest.mark.unit
def test_specialists_declare_both_decisions_candidates() -> None:
    # Both DECISIONS locations are declared as candidates; the CLI's existence
    # filter keeps whichever is real per repo.
    docs = SPECIALIST_TEMPLATES[Capability.DATABASE].grounding_docs
    assert ".context/DECISIONS.md" in docs
    assert ".context/docs/DECISIONS.md" in docs


# ----- procedure / domain dimensions ----------------------------------------

_DIMENSIONED = ("frontend", "api", "migration", "ci")


@pytest.mark.integration
def test_apply_writes_procedure_and_domain_per_capability(tmp_path: Path) -> None:
    root = _python_project(tmp_path)
    assert run_equip(["apply", str(root)]) == 0
    # Signal-gated: a bare pass on a stack with no frontend / api evidence
    # generates none of the dimensioned specialists.
    bare = json.loads((root / ".context" / "equipment.json").read_text("utf-8"))
    for cap in _DIMENSIONED:
        assert not [i for i in bare["items"] if cap in i["capabilities"]], cap
    for cap in _DIMENSIONED:
        assert run_equip(["add-specialist", cap, "--root", str(root)]) == 0
    data = json.loads((root / ".context" / "equipment.json").read_text("utf-8"))
    for cap in _DIMENSIONED:
        entries = [i for i in data["items"] if cap in i["capabilities"]]
        assert sorted(i["dimension"] for i in entries) == ["domain", "procedure"], cap
        for item in entries:
            assert (root / item["path"]).is_file()
            assert item["invariants"]
    # Legacy specialists carry no dimension key.
    legacy = [i for i in data["items"] if i["name"].endswith("-db-specialist")]
    assert legacy and "dimension" not in legacy[0]


@pytest.mark.integration
def test_second_apply_is_idempotent(tmp_path: Path) -> None:
    root = _python_project(tmp_path)
    assert run_equip(["apply", str(root)]) == 0
    manifest = root / ".context" / "equipment.json"
    equip_dir = root / ".context" / "equipment"
    before = (
        manifest.read_text("utf-8"),
        {
            p.relative_to(equip_dir).as_posix(): p.read_bytes()
            for p in equip_dir.rglob("*")
            if p.is_file()
        },
    )
    assert run_equip(["apply", str(root)]) == 0
    after = (
        manifest.read_text("utf-8"),
        {
            p.relative_to(equip_dir).as_posix(): p.read_bytes()
            for p in equip_dir.rglob("*")
            if p.is_file()
        },
    )
    assert before == after


@pytest.mark.unit
def test_manifest_item_without_dimension_loads() -> None:
    raw = {
        "kind": "agent",
        "name": "x-db-specialist",
        "path": ".context/equipment/x-db-specialist.md",
        "source": "generated",
    }
    item = EquipmentItem.from_dict(raw)
    assert item.dimension is None
    assert "dimension" not in item.to_dict()
    assert EquipmentItem.from_dict({**raw, "dimension": "domain"}).dimension == "domain"


@pytest.mark.unit
def test_proposal_signals_detect_new_capabilities() -> None:
    caps = capabilities_from_text("api endpoint, migrate backfill, github workflow")
    for cap in (Capability.API, Capability.MIGRATION, Capability.CI):
        assert cap in caps


# --- evidence gate, by named set: no evidence -> no db / search


@pytest.mark.unit
def test_no_evidence_generates_baseline_and_no_evidence_gated_specialist() -> None:
    decision = build_catalog(
        profile=_profile(),
        conventions=(),
        preflight=_report(),
        proj="backend",
    )
    names = {g.name for g in decision.generate}
    for capability in _ALWAYS_ON:
        assert f"backend-{SPECIALIST_TEMPLATES[capability].name_suffix}" in names
    for capability in _EVIDENCE_GATED:
        assert f"backend-{SPECIALIST_TEMPLATES[capability].name_suffix}" not in names


# --- contract 17: specialist_caps_from_manifest carry-forward


def _applied(
    name: str,
    *,
    capability: str,
    scope: EquipmentScope = EquipmentScope.PROJECT,
    requested_by: RequestedBy | None = RequestedBy.PROPOSAL,
    task_refs: tuple[str, ...] = (),
) -> EquipmentItem:
    return EquipmentItem(
        kind=EquipmentKind.AGENT,
        name=name,
        path=f".context/equipment/{name}.md",
        source=EquipmentSource.GENERATED,
        capabilities=(capability,),
        subagent_type=name,
        version="1.0.0",
        origin_hash="sha256:" + "0" * 64,
        scope=scope,
        requested_by=requested_by,
        task_refs=task_refs,
    )


def _manifest(*items: EquipmentItem) -> EquipmentManifest:
    return EquipmentManifest(schema_version=4, items=items)


def _write_proposal(context_dir: Path, slug: str, status: str) -> None:
    folder = context_dir / "proposals" / slug
    folder.mkdir(parents=True)
    (folder / "proposal.json").write_text(
        json.dumps({"status": status}), encoding="utf-8"
    )


@pytest.mark.unit
def test_project_scoped_item_carries_forward() -> None:
    manifest = _manifest(_applied("p-db", capability=Capability.DATABASE))
    assert specialist_caps_from_manifest(manifest) == (Capability.DATABASE,)


@pytest.mark.unit
@pytest.mark.parametrize(
    "requested_by", [RequestedBy.ADD_SPECIALIST, RequestedBy.LEGACY]
)
def test_add_specialist_and_legacy_task_items_carry_forward(
    requested_by: RequestedBy,
) -> None:
    manifest = _manifest(
        _applied(
            "p-sec",
            capability=Capability.SECURITY,
            scope=EquipmentScope.TASK,
            requested_by=requested_by,
        )
    )
    assert specialist_caps_from_manifest(manifest) == (Capability.SECURITY,)


@pytest.mark.unit
def test_task_item_with_only_finished_refs_is_dropped(tmp_path: Path) -> None:
    _write_proposal(tmp_path, "done-one", "done")
    _write_proposal(tmp_path, "gone-one", "superseded")
    audit = tmp_path / "audits" / "closed"
    audit.mkdir(parents=True)
    (audit / "report.md").write_text("# report\n", encoding="utf-8")
    manifest = _manifest(
        _applied(
            "p-perf",
            capability=Capability.PERFORMANCE,
            scope=EquipmentScope.TASK,
            task_refs=(
                "proposal:done-one",
                "proposal:gone-one",
                "audit:closed",
                "proposal:no-workspace",
            ),
        )
    )
    assert specialist_caps_from_manifest(manifest, context_dir=tmp_path) == ()


@pytest.mark.unit
def test_task_item_with_one_live_ref_carries_forward(tmp_path: Path) -> None:
    _write_proposal(tmp_path, "done-one", "done")
    _write_proposal(tmp_path, "live-one", "in_progress")
    manifest = _manifest(
        _applied(
            "p-docs",
            capability=Capability.DOCS,
            scope=EquipmentScope.TASK,
            task_refs=("proposal:done-one", "proposal:live-one"),
        )
    )
    assert specialist_caps_from_manifest(manifest, context_dir=tmp_path) == (
        Capability.DOCS,
    )


@pytest.mark.unit
def test_open_audit_ref_is_live(tmp_path: Path) -> None:
    (tmp_path / "audits" / "open").mkdir(parents=True)
    manifest = _manifest(
        _applied(
            "p-sec",
            capability=Capability.SECURITY,
            scope=EquipmentScope.TASK,
            task_refs=("audit:open",),
        )
    )
    assert specialist_caps_from_manifest(manifest, context_dir=tmp_path) == (
        Capability.SECURITY,
    )


@pytest.mark.unit
def test_task_item_carries_conservatively_without_context_dir() -> None:
    manifest = _manifest(
        _applied(
            "p-perf",
            capability=Capability.PERFORMANCE,
            scope=EquipmentScope.TASK,
            task_refs=("proposal:anything",),
        )
    )
    assert specialist_caps_from_manifest(manifest) == (Capability.PERFORMANCE,)


@pytest.mark.unit
def test_fresh_renders_drop_a_finished_task_specialist(tmp_path: Path) -> None:
    from dummyindex.context.domains.equip.generate.fresh import fresh_renders
    from dummyindex.context.domains.equip.lifecycle.manifest import write_manifest

    context_dir = tmp_path / ".context"
    context_dir.mkdir()
    baseline = fresh_renders(tmp_path, context_dir)
    _write_proposal(context_dir, "finished", "done")
    write_manifest(
        context_dir,
        _manifest(
            _applied(
                "p-db",
                capability=Capability.DATABASE,
                scope=EquipmentScope.TASK,
                task_refs=("proposal:finished",),
            )
        ),
    )

    assert set(fresh_renders(tmp_path, context_dir)) == set(baseline)


# --- one liveness definition: status done + open checklist stays live everywhere


def test_done_status_with_open_checklist_is_live_for_carry_forward_and_gc(
    tmp_path: Path,
) -> None:
    from dummyindex.context.domains.equip.constants import SCHEMA_VERSION
    from dummyindex.context.domains.equip.enums import EquipmentKind, EquipmentSource
    from dummyindex.context.domains.equip.lifecycle.hashing import content_hash
    from dummyindex.context.domains.equip.lifecycle.manifest import write_manifest
    from dummyindex.context.domains.equip.models import (
        EquipmentItem,
        EquipmentManifest,
    )
    from dummyindex.context.domains.gc.equipment import (
        enumerate_equipment_candidates,
    )

    context_dir = tmp_path / ".context"
    workspace = context_dir / "proposals" / "p1"
    workspace.mkdir(parents=True)
    (workspace / "proposal.json").write_text(
        json.dumps({"slug": "p1", "title": "p1", "status": "done"}), encoding="utf-8"
    )
    (workspace / "checklist.md").write_text("- [ ] T9 still open\n", encoding="utf-8")
    body = "# impl\n"
    rel = ".claude/agents/impl-p1.md"
    (tmp_path / rel).parent.mkdir(parents=True)
    (tmp_path / rel).write_text(body, encoding="utf-8")
    item = EquipmentItem(
        kind=EquipmentKind.AGENT,
        name="impl-p1",
        path=rel,
        source=EquipmentSource.GENERATED,
        capabilities=("database",),
        subagent_type="impl-p1",
        version="1.0.0",
        origin_hash=content_hash(body),
        scope=EquipmentScope.TASK,
        requested_by=RequestedBy.PROPOSAL,
        task_refs=("proposal:p1",),
    )
    manifest = EquipmentManifest(schema_version=SCHEMA_VERSION, items=(item,))
    write_manifest(context_dir, manifest)

    # Open checklist box keeps the ref live: the capability is carried forward.
    assert specialist_caps_from_manifest(manifest, context_dir=context_dir) == (
        "database",
    )
    # ...and GC must not offer the same item for deletion.
    assert enumerate_equipment_candidates(context_dir) == ()
