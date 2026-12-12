"""Anti-regression guard for shipped skill + generated-doc prose.

Deliberately string-level greps over ``dummyindex/skills/**`` and the generated-doc
templates: they fail if a known-bad remedy (``install --scope user``), a phantom CLI
verb (``dummyindex --recouncil``) or a stale schema version ("(v2)") reappears, and
pin the correctness fixes (the binding ``— via`` gate, read-only reconcile, the
update skill's version pin, the feature.json/INDEX.json field contract).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from dummyindex.context.domains import docbudget
from dummyindex.context.installer.common import _SIBLING_SKILLS
from dummyindex.context.output.bootstrap import generate_managed_block
from dummyindex.context.output.instructions import (
    PLAYBOOK_IDS,
    generate_how_to_use_md,
    generate_playbook_md,
)
from tests.paths import REPO_ROOT

_SKILLS_DIR = REPO_ROOT / "dummyindex" / "skills"


def _all_skill_markdown() -> dict[str, str]:
    """Every shipped skill markdown (SKILL.md, skill.md, council/*.md, …)."""
    out: dict[str, str] = {}
    for path in _SKILLS_DIR.rglob("*.md"):
        out[str(path.relative_to(REPO_ROOT))] = path.read_text(encoding="utf-8")
    return out


def _installed_skill_sources() -> tuple[tuple[str, str], ...]:
    """The family's markdown entry points copied as installed ``SKILL.md`` files."""
    paths = (_SKILLS_DIR / "skill.md", *_SKILLS_DIR.glob("*/SKILL.md"))
    return tuple(
        (str(path.relative_to(REPO_ROOT)), path.read_text(encoding="utf-8"))
        for path in sorted(paths)
    )


@pytest.mark.unit
def test_installed_skill_frontmatter_is_agent_skills_portable() -> None:
    """Keep shipped entry points on the interoperable Agent Skills surface.

    Frontmatter is only ``name`` + ``description``: ``allowed-tools`` is
    Claude-specific and tool availability belongs to the host. ``name`` must match
    the installed directory label from ``_SIBLING_SKILLS`` (``skills/plan/`` ->
    ``dummyindex-plan``); the top-level ``skill.md`` installs as bare ``dummyindex``.
    """
    sibling_labels = dict(_SIBLING_SKILLS)
    for rel, text in _installed_skill_sources():
        assert text.startswith("---\n"), f"{rel}: frontmatter is not first"
        _, frontmatter, _ = text.split("---", 2)
        values = {
            key.strip(): value.strip()
            for line in frontmatter.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
            for key, value in (line.split(":", 1),)
        }
        fields = {
            line.split(":", 1)[0].strip()
            for line in frontmatter.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }
        assert fields == {"name", "description"}, (
            f"{rel}: shared Agent Skill frontmatter must contain only name + "
            f"description, got {sorted(fields)}"
        )
        assert "allowed-tools" not in frontmatter
        assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", values["name"]), (
            f"{rel}: name is not a valid Agent Skills identifier"
        )
        assert len(values["name"]) <= 64, f"{rel}: name exceeds 64 characters"
        assert values["description"], f"{rel}: description is empty"
        assert len(values["description"]) <= 1024, (
            f"{rel}: description exceeds 1024 characters"
        )

        source_dir = Path(rel).parent.name
        expected_name = (
            "dummyindex" if source_dir == "skills" else sibling_labels[source_dir]
        )
        assert values["name"] == expected_name, (
            f"{rel}: frontmatter name {values['name']!r} does not match its "
            f"installed directory label {expected_name!r}"
        )


@pytest.mark.unit
def test_skill_bodies_name_the_portable_host_path() -> None:
    """Pin the "portable host path" wording so no skill body regresses to the old
    Codex-only "Codex path" / "Codex branch" labels."""
    sentinel = "portable host path"
    targets = (
        "skill.md",
        "plan/SKILL.md",
        "build/SKILL.md",
        "equip/SKILL.md",
        "audit/SKILL.md",
        "gc/SKILL.md",
        "fleet/SKILL.md",
    )
    offenders = [
        rel
        for rel in targets
        if sentinel not in (_SKILLS_DIR / rel).read_text(encoding="utf-8").lower()
    ]
    assert not offenders, (
        f"skill file(s) no longer name the portable host path: {offenders}"
    )


# --- Known-bad strings must never reappear in any shipped skill


@pytest.mark.unit
def test_no_install_scope_user_skew_remedy() -> None:
    """No shipped skill contains `install --scope user`, the old version-skew fix."""
    offenders = [
        rel
        for rel, text in _all_skill_markdown().items()
        if "install --scope user" in text
    ]
    assert not offenders, (
        "shipped skill(s) still prescribe `dummyindex install --scope user` as "
        f"the version-skew remedy: {offenders}"
    )


@pytest.mark.unit
def test_recouncil_never_presented_as_bare_cli_command() -> None:
    """Host skill invocations are valid; the bare CLI phantom verb is not."""
    # Phrases that prove the line is DISCLAIMING the phantom verb, not
    # prescribing it.
    disclaimers = ("not a", "not** a", "there is no", "no `dummyindex --recouncil`")
    offenders: list[str] = []
    for rel, text in _all_skill_markdown().items():
        for line in text.splitlines():
            if "dummyindex --recouncil" not in line:
                continue
            if "/dummyindex --recouncil" in line or "$dummyindex --recouncil" in line:
                continue  # the skill invocation form — correct
            if any(d in line for d in disclaimers):
                continue  # an explicit "this is NOT a CLI verb" disclaimer
            offenders.append(f"{rel}: {line.strip()}")
    assert not offenders, (
        "`dummyindex --recouncil` is presented as a CLI command (it is a skill "
        "invocation `/dummyindex --recouncil` or `$dummyindex --recouncil`): "
        f"{offenders}"
    )


@pytest.mark.unit
def test_no_doc_names_a_removed_evolve_verb() -> None:
    """Skill and doc text must not send an agent to the removed evolve loop."""
    removed = re.compile(
        r"dummyindex\.evolve|dummyindex-evolve"
        r"|evolve (?:learning|harvest|attribute|probation|evidence)\b"
    )
    allowed = {"docs/guide/07-cli.md"}  # the removal note
    offenders: list[str] = []
    for root in (_SKILLS_DIR, REPO_ROOT / "docs"):
        for path in sorted(root.rglob("*.md")):
            rel = path.relative_to(REPO_ROOT).as_posix()
            if rel in allowed:
                continue
            lines = path.read_text(encoding="utf-8").splitlines()
            offenders += [
                f"{rel}:{number}"
                for number, line in enumerate(lines, 1)
                if removed.search(line)
            ]
    assert not offenders, f"text names the removed evolve loop: {offenders}"


@pytest.mark.unit
def test_no_stale_equipment_schema_version_in_skills() -> None:
    """equipment.json is schema v4. No skill may claim (v2)/(v3) or
    `schema_version 2`/`schema_version 3` as the live version."""
    bad = (
        "(v2)",
        "(v3)",
        "schema_version 2",
        "schema_version 3",
        "manifest v2",
        "manifest v3",
    )
    offenders: list[str] = []
    for rel, text in _all_skill_markdown().items():
        for token in bad:
            if token in text:
                offenders.append(f"{rel}: {token!r}")
    assert not offenders, f"stale equipment schema version in skill(s): {offenders}"


# --- Version-skew banner points at the safe diagnose-then-fix path


@pytest.mark.unit
def test_skew_banners_point_at_diagnosis_verb() -> None:
    """Every skill that carries the `__VERSION__` skew banner must route to
    `dummyindex context check --versions` (diagnose) + /dummyindex-update."""
    for rel, text in _all_skill_markdown().items():
        if "If they diverge" not in text:
            continue
        assert "context check --versions" in text, (
            f"{rel}: skew banner does not point at `context check --versions`"
        )
        assert "/dummyindex-update" in text, (
            f"{rel}: skew banner does not route to /dummyindex-update"
        )


# --- build skill: binding `— via` gate + non-dispatchable main-session items


def _build_skill() -> str:
    return (_SKILLS_DIR / "build" / "SKILL.md").read_text(encoding="utf-8")


@pytest.mark.unit
def test_build_skill_via_substitution_is_a_failure() -> None:
    text = _build_skill()
    assert "Substitution is a build failure" in text
    assert "BINDING routing" in text


@pytest.mark.unit
def test_build_skill_verify_demands_tool_provenance() -> None:
    text = _build_skill()
    # The verify step must require evidence the tagged tool ran.
    assert "the tool ran and produced the result" in text


@pytest.mark.unit
def test_build_skill_excludes_consumer_specific_canvas_gate() -> None:
    """A consumer repo's project-specific canvas-to-code gate must NOT ship here."""
    text = _build_skill()
    assert "canvas-to-code" not in text
    assert ".canvas-to-code/state" not in text


@pytest.mark.unit
def test_build_skill_marks_gate_and_main_session_undispatchable() -> None:
    text = _build_skill()
    assert "main-session" in text
    # GATE / via items are handled in-session, never dispatched.
    assert "GATE" in text
    assert "never" in text.lower()


# --- build-dispatch-fanout-fix: two-class via rule + models disclosure


def _plan_skill() -> str:
    return (_SKILLS_DIR / "plan" / "SKILL.md").read_text(encoding="utf-8")


@pytest.mark.unit
def test_plan_skill_teaches_the_two_class_via_rule() -> None:
    """Plan step 6 must separate agent tags from binding tool tags — the old
    guidance taught bare generated-agent names, which serialized dispatch."""
    text = _plan_skill()
    assert "two tag" in text.lower()
    assert "— via agent:<name>" in text
    assert "Never write\n     a bare generated-agent name after a plain `— via`" in (
        text
    )


@pytest.mark.unit
def test_plan_skill_step8_assertion_is_two_class() -> None:
    """The checklist-derivation step may not claim every `— via` item is
    main-session: only GATE + binding tool tags are; agent tags fan out."""
    text = _plan_skill()
    assert "binding* via-tagged items" in text
    assert "dispatches as a subagent unit" in text
    # The blanket pre-fanout claim is gone.
    assert "classifies both `**GATE**` and `— via` items" not in text


@pytest.mark.unit
def test_build_skill_documents_models_disclosure_and_route() -> None:
    """The build skill's opening step prints the effective-model line, and
    --route / proposal routing / upgrade_note are documented for conductors."""
    text = _build_skill()
    assert "models: implementer=<x> auditor=<y> decisions=<z>" in text
    assert "--route k=v" in text
    assert '"routing"' in text  # the proposal.json block
    assert "upgrade_note" in text
    # Precedence is spelled out once, in the disclosure step.
    assert "invocation >\n     proposal > unset" in text


# --- gc skill: non-dispatchable gates, ordered contract, no bare delete


def _gc_skill() -> str:
    return (_SKILLS_DIR / "gc" / "SKILL.md").read_text(encoding="utf-8")


@pytest.mark.unit
def test_gc_skill_marks_confirm_non_dispatchable() -> None:
    """The user-confirm step (step 4) is pinned as a human decision, never handed
    to a subagent. No repo is exempt from ``--auto``."""
    text = _gc_skill()
    # The non-dispatchable / human-decision markers must be present.
    assert "non-dispatchable" in text
    assert "human-decision" in text
    # Step 4 is explicitly the user-confirm gate, marked non-dispatchable.
    assert "CONFIRM WITH THE USER" in text
    assert "NOT dispatchable to a subagent" in text
    assert "Dogfooding" not in text
    # And the discipline section pins step 4.
    assert "user-confirm" in text
    assert "NOT dispatchable" in text


@pytest.mark.unit
def test_gc_skill_documents_ordered_contract() -> None:
    """The pipeline's key tokens appear, in order, so a reorder or a dropped confirm
    gate fails."""
    text = _gc_skill()
    ordered_tokens = (
        "gc status",
        "PageIndex walk",
        "user-confirm",
        "gc delete",
        "gc stamp",
        "reconcile",
    )
    # Each token must be present.
    for token in ordered_tokens:
        assert token in text, f"ordered-contract token missing: {token!r}"
    # And in order on the one-line `→`-joined pipeline summary.
    contract_lines = [
        line
        for line in text.splitlines()
        if "gc status" in line and "gc stamp" in line and "→" in line
    ]
    assert contract_lines, "no single-line ordered contract found in gc SKILL.md"
    contract = contract_lines[0]
    positions = [contract.index(tok) for tok in ordered_tokens]
    assert positions == sorted(positions), (
        f"ordered-contract tokens are out of order in the pipeline summary: "
        f"{dict(zip(ordered_tokens, positions, strict=True))}"
    )


@pytest.mark.unit
def test_gc_skill_states_never_a_bare_delete_sentinel() -> None:
    """The skill explicitly forbids ever showing a bare `gc delete`. Pin the
    sentinel sentence so the contract can't be silently dropped."""
    text = _gc_skill()
    assert "Never show a bare `gc delete`" in text


@pytest.mark.unit
def test_gc_skill_no_runnable_gc_delete_without_yes() -> None:
    """Every runnable `gc delete` carries `--yes`, `--auto` or says dry-run.

    The real guard behind the "Never show a bare `gc delete`" sentinel. A line is
    runnable when `gc delete` is followed, past any args, by a `--flag` or a
    trailing backslash; prose such as the `→` contract summary is exempt.
    """
    invocation = re.compile(r"gc delete\b[^\n`]*?(--\w|\\\s*$)")
    offenders: list[str] = []
    for line in _gc_skill().splitlines():
        if "gc delete" not in line:
            continue
        if not invocation.search(line):
            continue  # a prose / pipeline reference, not a runnable command
        if "--yes" in line:
            continue  # carries the explicit confirm flag
        if "--auto" in line:
            continue  # the CLI refuses what git cannot restore
        if "dry-run" in line.lower():
            continue  # explicitly a dry-run, removes nothing
        offenders.append(line.strip())
    assert not offenders, (
        "runnable `gc delete` invocation(s) lack `--yes`/`--auto` and are not marked "
        f"a dry-run: {offenders}"
    )


@pytest.mark.unit
def test_gc_skill_auto_deletes_only_what_git_restores() -> None:
    text = _gc_skill()
    assert "`--auto` removes only a committed, clean workspace" in text
    assert (
        "**Then confirm the rest:** refused doc rows, equipment and all code." in text
    )
    assert "A subagent never decides, confirms or runs a deletion." in text
    assert "Requires explicit user confirmation before every deletion" not in text
    # The CLI has no liveness guard for council scratch: the rule comes first.
    council = "gc delete --kind council  --slug <feature-id> --auto"
    assert text.index(
        "Never delete the scratch of a council that still runs."
    ) < text.index(council)
    # `--auto` never reaches code or equipment.
    for line in text.splitlines():
        if "gc delete" in line and "--auto" in line:
            assert "equipment" not in line


@pytest.mark.unit
def test_gc_skill_batch_sweep_phrases() -> None:
    """Pin the recommendation-driven batch-sweep phrases in the gc skill."""
    text = _gc_skill()
    for phrase in (
        "one batch table",
        "one explicit confirmation",
        "excluded from the batch",
        "gc closeout --draft",
        "blocked at delete",
        "ran, found nothing to retire",
    ):
        assert phrase in text, f"batch-sweep phrase missing: {phrase!r}"


# --- plan skill: agent-availability resolution + open-decisions rule ---------


def _plan_skill() -> str:
    return (_SKILLS_DIR / "plan" / "SKILL.md").read_text(encoding="utf-8")


@pytest.mark.unit
def test_plan_skill_uses_host_native_critics() -> None:
    text = _plan_skill()
    assert "active host's native delegation mechanism" in text
    assert "built-in `explorer` subagents" in text
    assert "Do not inspect or create `.claude/agents/`" in text


@pytest.mark.unit
def test_plan_prepares_shared_capabilities_without_assuming_native_tools() -> None:
    text = " ".join(_plan_skill().split())
    assert "equip apply --for-proposal" in text
    assert "`.context/equipment.json`" in text
    assert "not proof that the current host can call" in text
    assert "Missing native equipment never blocks" in text


@pytest.mark.unit
def test_build_delegates_selected_capability_and_policy_on_every_host() -> None:
    text = " ".join(_build_skill().split())
    assert "read `role_path`" in text
    assert "include the full capability mandate" in text
    assert "only the policies that this session selected" in text
    assert "Never stop solely because Claude equipment is missing" in text
    assert "sanctioned seam on every host" in text


@pytest.mark.unit
@pytest.mark.parametrize("skill", ["build", "plan", "equip"])
def test_skills_apply_ponytail_by_default_and_never_install_silently(
    skill: str,
) -> None:
    """Ponytail is default-on when exposed; the old selected-and-exposed gate is gone."""
    text = " ".join(
        (_SKILLS_DIR / skill / "SKILL.md").read_text(encoding="utf-8").split()
    )
    assert "Ponytail applies by default when exposed" in text
    assert "`SubagentStart` hook already injects it" in text
    assert "Never silently install it" in text
    assert "Ponytail is selected" not in text


@pytest.mark.unit
def test_equip_prepares_shared_bodies_with_optional_native_adapters() -> None:
    text = " ".join(_equip_skill().split())
    assert "`.context/equipment/<name>.md`" in text
    assert "--platform claude" in text
    assert "Ordinary preparation creates no new Claude setup" in text
    assert "edited/evolved files stay put" in text
    assert "never teach by editing a native pointer" in text
    assert "stop this skill" not in text


@pytest.mark.unit
def test_codex_onboarding_and_audit_use_current_without_claude_hooks() -> None:
    onboarding = (_SKILLS_DIR / "council" / "05-onboarding.md").read_text(
        encoding="utf-8"
    )
    audit = (_SKILLS_DIR / "audit" / "SKILL.md").read_text(encoding="utf-8")
    onboarding_flat = " ".join(onboarding.split())
    audit_flat = " ".join(audit.split())
    assert "--model current --no-hook" in onboarding_flat
    assert "Do **not** offer Claude model labels" in onboarding_flat
    assert "Codex has a native hook system" in onboarding_flat
    assert "On Codex, always pass `--model current`" in audit_flat
    assert "Do not offer Claude labels" in audit_flat


@pytest.mark.unit
def test_plan_skill_keeps_open_decisions_out_of_checklist() -> None:
    text = _plan_skill()
    assert "Open decisions never become" in text
    assert "## Decisions" in text
    assert "<!-- check:" in text
    assert "<!-- deferred:" in text
    assert "--lint" in text
    # No GATE items and no ask-the-user steps; the planner decides.
    assert "**GATE**" not in text
    assert "and ask the user" not in text
    assert "escalates to the user" not in text


@pytest.mark.unit
def test_plan_skill_says_read_before_editing() -> None:
    text = _plan_skill()
    assert "before editing it" in text
    assert "never replace unread content blindly" in text


# --- equip skill: shared capability ownership


def _equip_skill() -> str:
    return (_SKILLS_DIR / "equip" / "SKILL.md").read_text(encoding="utf-8")


@pytest.mark.unit
def test_equip_uses_real_project_checks_and_hash_owned_learning() -> None:
    text = " ".join(_equip_skill().split())
    assert "Verify actual work with the project's checks" in text
    assert "through `equip patch`" in text
    assert "updates the canonical body's hash and version" in text
    assert "equip eval" not in text
    assert "equip benchmark" not in text


# --- update skill: version pinning


@pytest.mark.unit
def test_update_skill_documents_version_pinning() -> None:
    text = (_SKILLS_DIR / "update" / "SKILL.md").read_text(encoding="utf-8")
    assert "If the user passed a version/tag" in text
    assert "verbatim" in text
    # The frontmatter/title should advertise the optional positional arg.
    assert "/dummyindex-update <version" in text or "<version|tag>" in text


@pytest.mark.unit
def test_update_skill_documents_automatic_upgrade() -> None:
    """The upgrade is automatic: install, context init and the SessionStart hook run
    `context upgrade --if-stale`. The manual `equip refresh` fallback is gone."""
    text = (_SKILLS_DIR / "update" / "SKILL.md").read_text(encoding="utf-8")
    assert "dummyindex context upgrade --if-stale" in text
    assert "SessionStart" in text
    assert "no manual fallback" in text
    assert "USER_MODIFIED" in text
    assert "equipment.json" in text
    assert "equip refresh" not in text
    assert "run the same upgrade in-process" in text


@pytest.mark.unit
def test_gc_skill_keeps_dead_docs_and_equipment_text_separate() -> None:
    """Dead-docs flags and the no-op note stay under the dead-docs row, not equipment."""
    text = (_SKILLS_DIR / "gc" / "SKILL.md").read_text(encoding="utf-8")
    docs_row = text.split("- **Dead docs → CLI delete")[1].split("- **Equipment")[0]
    equip_row = text.split("- **Equipment → CLI delete")[1].split("- **Trivially-dead")[
        0
    ]
    assert "One failure does not stop the others." in docs_row
    assert "--force-partial" in docs_row
    assert "idempotent no-op" in docs_row
    assert "--force-partial" not in equip_row
    assert "--allow-untracked" not in equip_row
    assert "`--force` only after that item's confirm." in equip_row
    assert "Library entries stay." in equip_row


@pytest.mark.unit
def test_update_skill_restyle_runs_after_verify_step() -> None:
    """`context restyle` sits in a numbered step after `### 4. Verify the result`."""
    text = (_SKILLS_DIR / "update" / "SKILL.md").read_text(encoding="utf-8")
    step_re = re.compile(r"^### (\d+)\. (.+)$", re.MULTILINE)
    heads = [(int(m.group(1)), m.group(2), m.start()) for m in step_re.finditer(text)]
    verify = [n for n, title, _ in heads if title == "Verify the result"]
    assert verify, "update SKILL.md lost its 'Verify the result' step"
    restyle_steps = []
    for idx, (num, _title, start) in enumerate(heads):
        end = heads[idx + 1][2] if idx + 1 < len(heads) else len(text)
        if "context restyle" in text[start:end]:
            restyle_steps.append(num)
    assert restyle_steps, "no update step names `context restyle`"
    assert all(num > verify[0] for num in restyle_steps), (
        f"`context restyle` in step(s) {restyle_steps}, not after verify step {verify[0]}"
    )


@pytest.mark.unit
def test_update_skill_restyle_gate_and_report_lines() -> None:
    text = (_SKILLS_DIR / "update" / "SKILL.md").read_text(encoding="utf-8")
    assert "already restyled" in text
    assert "context prose  restyled N doc(s) (ASD-STE100 ruleset N)" in text
    assert (
        "context prose  restyle pending — resume: dummyindex context restyle status"
        in text
    )


@pytest.mark.unit
def test_update_skill_layers_at_target_still_run_restyle_check() -> None:
    """Idempotent exit must still run the step 5 gate before it ends."""
    text = " ".join(
        (_SKILLS_DIR / "update" / "SKILL.md").read_text(encoding="utf-8").split()
    )
    assert "run the step 5 check" in text
    assert "Stop only when step 5 skips" in text
    assert "`already restyled`" in text
    assert "`nothing to restyle`" in text


@pytest.mark.unit
def test_update_skill_taxonomy_rule_lists_names_ids_and_file_sets() -> None:
    """Taxonomy is feature names, ids and file sets. Conventions are rewritten by restyle."""
    text = " ".join(
        (_SKILLS_DIR / "update" / "SKILL.md").read_text(encoding="utf-8").split()
    )
    assert "change the taxonomy (feature names, feature IDs, file sets)" in text
    assert "abstracts, conventions, audits" not in text


# --- trivial-filter doc: where the count fields live


@pytest.mark.unit
def test_trivial_filter_doc_locates_count_fields_in_index_json() -> None:
    text = (_SKILLS_DIR / "council" / "18-filter-trivial.md").read_text(
        encoding="utf-8"
    )
    assert "features/INDEX.json" in text
    # It must say feature.json does NOT carry the count fields.
    assert "not** in `features/<id>/feature.json`" in text
    assert "len()" in text


# --- generated-doc templates: correct update-path contract


@pytest.mark.unit
def test_how_to_use_describes_reconcile_as_read_only() -> None:
    h = generate_how_to_use_md()
    assert "writes nothing" in h
    assert "reconcile-stamp" in h
    # rebuild --changed must be qualified as preserving curated docs.
    assert "rebuild --changed" in h
    assert "preserve" in h.lower()


@pytest.mark.unit
def test_how_to_use_drops_blanket_no_handedit_rule() -> None:
    h = generate_how_to_use_md()
    # In-session feature-doc edits are sanctioned, so the absolute claim is gone.
    assert "All files are regenerated on rebuild" not in h


@pytest.mark.unit
def test_how_to_use_documents_index_json_field_names() -> None:
    h = generate_how_to_use_md()
    assert "feature_id" in h
    # And warns `id` is wrong / `features` is the wrapper key.
    assert "not** `id`" in h or "not `id`" in h or "*not* `id`" in h


@pytest.mark.unit
def test_how_to_use_user_overrides_index() -> None:
    h = generate_how_to_use_md()
    assert "win" in h.lower()


@pytest.mark.unit
def test_managed_block_describes_reconcile_correctly() -> None:
    m = generate_managed_block()
    # reconcile is read-only; the procedure folds it in.
    assert "writes nothing" in m or "read-only" in m
    assert "reconcile-stamp" in m
    assert "user wins" in m.lower()
    # The false claim that `reconcile` itself folds code into the taxonomy is gone.
    assert "reconcile` folds" not in m


# --- codebase-scan council doc: ranked-seed editing contract


def _scan_council_doc() -> str:
    return (_SKILLS_DIR / "council" / "58-codebase-scan.md").read_text(encoding="utf-8")


@pytest.mark.unit
def test_codebase_scan_doc_edits_the_ranked_seed() -> None:
    """Authors EDIT the PageRank-ranked shortlist, not invent from scratch; the old
    "keep maybe a third" framing must never come back."""
    text = _scan_council_doc()
    assert "ranked shortlist" in text
    assert "edit the ranked shortlist" in text.lower()
    assert "keep maybe a third" not in text


@pytest.mark.unit
def test_codebase_scan_doc_requires_symbol_ref_and_evidence() -> None:
    """Repo-owned nodes need a `symbolRef`, every node EXTRACTED/INFERRED
    `evidence`; groups are grounded in `graph-communities.json`."""
    text = _scan_council_doc()
    assert "`symbolRef`" in text
    assert "`evidence`" in text
    assert "EXTRACTED" in text
    assert "INFERRED" in text
    assert "verbatim" in text
    # Named at least twice: once as an input, once as the group scaffold.
    assert text.count("graph-communities.json") >= 2


@pytest.mark.unit
def test_codebase_scan_doc_carries_current_caps() -> None:
    """Caps doubled to 120/240 with an explicit 40–80 aim; the pre-upgrade
    60/120 caps and 20–40 aim must be gone."""
    text = _scan_council_doc()
    assert "`graph.nodes` ≤ 120" in text
    assert "`graph.edges` ≤ 240" in text
    assert "40–80" in text
    assert "≤ 60" not in text
    assert "20–40" not in text


@pytest.mark.unit
def test_codebase_scan_doc_keeps_strong_sections() -> None:
    """AI-surface hunting, the scan-check loop, the load-bearing warning and the
    skip logic all survive the rewrite."""
    text = _scan_council_doc()
    assert "## Finding the AI surface" in text
    assert "## Skip logic" in text
    assert "load-bearing, not decoration" in text
    assert "dummyindex context scan-check" in text


@pytest.mark.unit
def test_skill_md_scan_phase_matches_current_caps() -> None:
    """skill.md's scan-phase summary must not still claim the 60-node cap."""
    text = (_SKILLS_DIR / "skill.md").read_text(encoding="utf-8")
    assert "≤ 60-node" not in text
    assert "40–80" in text


@pytest.mark.unit
def test_playbooks_pair_rebuild_with_reconcile_for_new_files() -> None:
    """A playbook that names `rebuild --changed` also points at reconcile, which
    new files need."""
    for pid in PLAYBOOK_IDS:
        body = generate_playbook_md(pid)
        if "rebuild --changed" not in body:
            continue
        assert "reconcile" in body, (
            f"playbook {pid!r} closes on `rebuild --changed` without mentioning "
            "the reconcile procedure for new files"
        )


# --- fleet skill: red-flag rules + zero hardcoded identifiers


def _fleet_skill() -> str:
    return (_SKILLS_DIR / "fleet" / "SKILL.md").read_text(encoding="utf-8")


@pytest.mark.unit
def test_fleet_skill_carries_resume_from_state_and_foreground_rules() -> None:
    """The fleet skill's two red flags: resume MUST come from committed artifacts,
    never transcripts, and success is verified in the foreground."""
    text = _fleet_skill()
    # Resume-from-state-only rule.
    assert "Resume-from-state only" in text or "resume from" in text.lower()
    assert "transcript" in text.lower()
    assert "RUN-MANIFEST.md" in text and "state.json" in text
    assert "fleet status" in text and "fleet next" in text
    # Foreground verification rule (the orchestrator ground-rules block).
    assert "Verify in the FOREGROUND" in text or "FOREGROUND" in text
    # The magic-word report vocabulary matches the manifest's commit policy.
    for word in ("DONE", "BLOCKED", "GATED"):
        assert word in text
    # Stage-only-owned-files discipline.
    assert "ONLY files" in text
    # Merge phase is opt-in.
    assert "opt-in" in text.lower()


@pytest.mark.unit
def test_fleet_skill_has_no_hardcoded_project_identifiers() -> None:
    """Repo/team/tracker names come from the run manifest or flags, never the skill."""
    text = _fleet_skill()
    for banned in (
        "BOS-Mono",
        "Ahmed",
        "Linear",  # tracker stays host-side — named generically instead
        "Jira",
        "GitHub Projects",
        "dummyindex/fleet-runner",  # a specific proposal slug
    ):
        assert banned not in text, f"fleet SKILL.md hardcodes {banned!r}"


# --- knowledge-lifecycle: word-budget ratchets + placement / no-live-test rules

_SKILL_RATCHET = REPO_ROOT / "tests" / "data" / "skill-budget.txt"
_CONTEXT_RATCHET = REPO_ROOT / ".context" / "doc-budget.txt"


@pytest.mark.unit
def test_packaged_skill_word_counts_within_ratchet() -> None:
    ratchet = docbudget.read_ratchet(_SKILL_RATCHET)
    violations = docbudget.check(REPO_ROOT, ratchet, docbudget.BudgetGroup.SKILLS)
    assert not violations, (
        "packaged skill(s) over word budget: "
        f"{[(v.path, v.words, v.limit) for v in violations]}"
    )


@pytest.mark.unit
def test_skill_ratchet_covers_every_packaged_skill_without_stale_entries() -> None:
    ratchet = docbudget.read_ratchet(_SKILL_RATCHET)
    packaged = {
        path.relative_to(REPO_ROOT).as_posix()
        for path in _SKILLS_DIR.glob("*/SKILL.md")
    }
    entries = {name for name in ratchet if name.endswith("/SKILL.md")}
    assert not packaged - entries, (
        f"skill(s) missing from skill-budget.txt: {sorted(packaged - entries)}"
    )
    assert not entries - packaged, (
        f"stale skill-budget.txt entries: {sorted(entries - packaged)}"
    )


@pytest.mark.unit
def test_primary_skill_documents_placement_rule() -> None:
    text = (_SKILLS_DIR / "skill.md").read_text(encoding="utf-8")
    assert "## Placement rule" in text


@pytest.mark.unit
def test_plan_skill_carries_no_live_testing_rule() -> None:
    text = _plan_skill()
    assert "No live-testing items" in text
    assert "live-ok" in text


@pytest.mark.unit
def test_context_doc_budget_ratchet_exists_and_passes() -> None:
    assert _CONTEXT_RATCHET.is_file(), ".context/doc-budget.txt is missing"
    ratchet = docbudget.read_ratchet(_CONTEXT_RATCHET)
    violations = docbudget.check(REPO_ROOT, ratchet, docbudget.BudgetGroup.CONTEXT)
    assert not violations, (
        "context doc(s) over word budget: "
        f"{[(v.path, v.words, v.limit) for v in violations]}"
    )
