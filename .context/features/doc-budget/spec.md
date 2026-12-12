# Feature: Doc budget ratchet

`confidence: EXTRACTED`

Caps word counts and strict style violations of authored `.context/` docs and `SKILL.md` files. A recorded doc may not grow. Entry points: `dummyindex context check --budget|--style` (`dummyindex/context/cli/check.py:75-87`) and `dummyindex context restyle` (`dummyindex/context/cli/restyle.py:21-33`).

## Behavior

- Three groups, each with a ratchet file. Paths and ceilings: `dummyindex/context/domains/docbudget/constants.py:20-30`.
- Growth fails. An unrecorded doc over its ceiling fails (`dummyindex/context/domains/docbudget/ratchet.py:184-199`).
- Strict style rules: sentence over 20 words, paragraph over 6 sentences, contraction, semicolon, filler. `ing-form` and `passive` only print (`dummyindex/context/domains/docbudget/style.py:102-110`).
- Generated docs carry no entry. Style scope also covers playbooks, proposals and audits. `restyle` reuses `CURATED_STYLE_GLOBS` for its curated tier (`dummyindex/context/domains/docbudget/ratchet.py:50-74`).
- `--update-ratchet` lowers entries and drops deleted docs. It refuses growth and an unrecorded doc over the ceiling, except in STYLE (`dummyindex/context/domains/docbudget/ratchet.py:202-233`).
- A missing ratchet reads as empty. A malformed line exits 2 (`dummyindex/context/domains/docbudget/ratchet.py:133-150`, `dummyindex/context/cli/check.py:290-293`).
- The style ratchet header `# ruleset N` marks the rule version. An older header re-seeds (`dummyindex/context/domains/docbudget/ratchet.py:257-269`).
- `restyle plan|begin|next|done|stamp|status` rewrites curated docs. `done` fails when a citation, code span, numeral or negation word is lost. `begin` needs `--all` or `--max-units N`. `stamp` re-seeds both ratchets and records `restyled_ruleset`. A failed write restores both ratchets (`dummyindex/context/domains/restyle/run.py:235-329`).
- `tests/data/repo-style-budget.txt` holds the zero-violation ratchet of repo docs (`tests/test_repo_doc_style.py:14-21`).

## Tests

- `tests/context/domains/docbudget/`, `tests/context/domains/restyle/`, `tests/context/cli/test_restyle.py`, `tests/test_repo_doc_style.py`.
