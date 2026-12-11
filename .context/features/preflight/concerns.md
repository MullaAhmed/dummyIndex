## Data integrity

- **Read-only by construction, so no write-integrity surface.** `build_preflight_report` resolves the root and builds one frozen `PreflightReport` from value-returning probes. Nothing writes (`inventory.py:29-63`, `inventory.py:1-8`). The atomic-write and schema-version rules in `.context/conventions/data-access.md:5-13` do not apply. This feature persists nothing. No concern.

- **Ownership is correct and conservative.** `context_ownership` treats a missing or empty `.context/` as ABSENT. A `meta.json` JSON object with `dummyindex_version` is OURS. Everything else is FOREIGN, and the probe never raises (`ownership.py:36-42`, `ownership.py:53-59`). `_owned_flag` collapses this to `None` for ABSENT and `is OURS` otherwise (`inventory.py:66-75`). The probe skips the strict `read_meta`, so a newer `schema_version` still reads OURS (`ownership.py:6-7`). No concern.

- **Settings parse failure is sound, with one accuracy nit.** An OSError, a JSONDecodeError, and a non-dict top level all give `parseable=False` (`inventory.py:87-102`). The inventory stays empty and does not crash. The nit sits at `inventory.py:118-120`. A non-string `command` becomes `""`. The sentinel test fails for it, so the else branch sets `event_has_user=True` (`inventory.py:131-132`). A null-command entry then counts as a user hook. The error is low severity and errs toward leaving things alone.

- **The hook walk is safe on odd shapes.** A non-list `entries` value is skipped (`inventory.py:112-113`). A non-dict entry gives `inner=None`, and a non-list `inner` skips the inner loop (`inventory.py:116-117`). Nulls and non-dict hooks raise nothing. This matches the never-raise decision in `plan.md`. No concern.

- **An unreadable `.context/` reads as FOREIGN.** `_is_empty_dir` returns `False` on OSError (`ownership.py:45-50`). The caller then treats the directory as foreign. That is the safe direction, because dummyindex will not write into it. No concern.

- **Git-clean edge cases are handled.** `_git_clean` returns `None` on OSError, on ValueError, and on a non-zero exit code. It returns `True` only for empty porcelain output (`inventory.py:190-194`). A non-git repo gives `None`, never a false `True` (`inventory.py:46-47`). `GIT_OPTIONAL_LOCKS=0` stops a stranded `index.lock` (`inventory.py:182-189`). Untracked files read as not clean. No concern.

- **Comments name only SessionStart, but five events count.** The comments at `inventory.py:125-128` and `dummyindex/context/domains/preflight/models.py:22` say the managed hook is the SessionStart hook. `CURRENT_CLAUDE_EVENTS` holds five events (`dummyindex/context/hooks.py:268-274`). The code accepts a sentinel under any of them (`inventory.py:129`). A settings file with the sentinel only under `Stop` reads as installed, with the text "refreshed in place" (`render.py:147-148`). Install then adds the missing events. The text under-reports that. The severity is low. Fix the comments, or narrow the check to the full event set.

- **The requirements skip matches by substring.** A command that holds `DUMMYINDEX_REQUIREMENTS` is dropped before any other test (`inventory.py:121-123`). A user script that quotes that string hides its event from `user_hook_events`. The `SENTINEL` test has the same trust level (`inventory.py:124`). The risk is a missed leave-untouched line only. Severity is low.

## Security

The adversarial lens is a hostile repo that a user opens and then runs `dummyindex context preflight` on. The domain reads untrusted local config: `.claude/settings.json`, `.claude/**`, and `.context/meta.json`. The surface is small. It is read-only, local, and has no network and no eval. Code wins where it disagrees with prose.

- **No sensitive settings content reaches the report. Verified clean.** `_inspect_settings` reads each hook `command` only to test for a sentinel. It then drops the string (`inventory.py:118-131`). `SettingsState` carries booleans and event-name keys only (`dummyindex/context/domains/preflight/models.py:15-30`). `PreflightReport.to_dict()` emits booleans, the resolved root, and path lists. It never emits a file body (`dummyindex/context/domains/preflight/models.py:51-63`). Secrets, env values, and full command lines cannot reach the markdown or the JSON.

- **LOW: hook-event keys print verbatim.** `user_hook_events` comes from `hooks_block.items()` keys (`inventory.py:111`). A hostile file controls those keys and no code checks them. `_join` prints them under "your hooks under" (`render.py:46-50,116-120`). Newlines, markdown, or ANSI escapes in a key reach the terminal. The impact is cosmetic, with no code execution. Fix: escape control characters and cap the length before the render.

- **LOW: a symlinked `.claude/rules/` can leak absolute paths.** `_list_rule_files` globs `**/*.md` and calls `is_file()`. Both follow symlinks (`inventory.py:149-151`). On Python 3.12 and older, `**` also enters symlinked directories. A link to an out-of-repo target makes `relative_to` raise `ValueError`. The fallback then keeps the absolute path (`inventory.py:152-155`). The renderer prints it (`render.py:42`). The agent glob follows symlinks too (`inventory.py:163`). The report shows a path and never a file body. Fix: skip entries whose real path leaves `project_root`.

- **LOW: reads have no size cap.** `_has_managed_block` reads all of `CLAUDE.md` (`inventory.py:166-170`). `_has_dummyindex_marker` reads all of `meta.json` (`ownership.py:53-59`). A huge file, or a link to a device that never ends, exhausts memory. Both calls catch OSError and do not catch a memory failure. The attack needs a hostile repo and gives no privilege. Fix: read a capped prefix, because both markers sit early.

- **`_git_clean` cannot be injected.** The argv is the fixed list `["git", "status", "--porcelain"]`. No shell runs, and no repo data enters the command. Only `cwd` and the `GIT_OPTIONAL_LOCKS` env vary (`inventory.py:182-189`). `is_git_repo` gates the call (`inventory.py:46-47`). A poisoned `PATH` can shadow `git`, which is a trust assumption of the whole tool. No concern.

- **Hostile JSON degrades safely.** Every external read has a guard. The settings read catches OSError, JSONDecodeError, and a non-dict top level (`inventory.py:87-102`). The `meta.json` read also catches UnicodeDecodeError (`ownership.py:57`). A bad config reads as unparseable or foreign. It never raises and never writes. No concern.

## Product surface

The lens is a developer who reads the report before the index build. Does it say what gets written, what is safe, and what to do about each warning? It must have no false alarm and no blind spot.

- **The headline shape is clear.** The sections are Will write, Will leave untouched, Warnings, and State. Each managed line states its scope inline (`render.py:22-25`). No gap.

- **`.context/**` is over-claimed for an absent or empty directory.** The managed line shows `.context/**` whenever `context_owned is not False` (`render.py:71-76`). A fresh build and an in-place overwrite read the same in the top block. Only the State line tells them apart (`render.py:123-130`). The gap is minor.

- **The dirty-tree warning fires on untracked-only trees.** `_git_clean` returns `False` for any porcelain output, `??` lines included (`inventory.py:192-194`). The warning then says "commit or stash first" (`render.py:94-98`). A normal first run on a repo with new files sees this. The skill calls the dirty tree advisory (`dummyindex/skills/skill.md:215-224`). The report text is harsher than that intent. Untracked-only writes land in new files and stay reversible.

- **The managed-paths promise names one SessionStart hook, but install writes more.** The report says `.claude/settings.json` gets "one additive SessionStart hook" (`render.py:24`). Install writes five sentinel hooks (`dummyindex/context/hooks.py:268-274`). It also writes the required-setup gate and upgrade hooks (`hooks_requirements.py:132-152`, `dummyindex/context/hooks.py:517`). The State line repeats the single-hook claim (`render.py:149`). A user cannot see the real write set before it happens. Fix: name the events, or say "additive hooks".

- **No warning when a user hook shares an installed event.** The user hook events appear only as a leave-untouched line (`render.py:46-52`). Install now targets five events, so a collision is likely (`inventory.py:129`). The user hook stays and both hooks fire. The plan lists this as an open question.

- **The unparseable-settings warning omits the blast radius.** The text says dummyindex will refuse to touch the file (`render.py:89-93`). It does not say that the rest of the build continues. Only the hook step skips (`dummyindex/skills/skill.md:212-214`). The user cannot tell a hard stop from a partial skip.

- **The foreign-`.context/` warning is the model for the others.** It states the verdict, the reason, and the guarantee. It gives an exact remedy, `mv .context .context.other` (`render.py:81-88`). No gap.

- **"Every source file" is true for the standard flow only.** The leave-untouched block says dummyindex touches no source file (`render.py:53`). `/dummyindex-equip` runs apart and may write more into `.claude/` (`dummyindex/skills/skill.md:220-222`). The report does not scope its promise to the standard flow.

- **Truncation keeps an honest count.** `_join` shows 8 items and adds `+N more` (`render.py:116-120`). `_leave_line` prefixes the true count (`render.py:110-113`). No gap.
