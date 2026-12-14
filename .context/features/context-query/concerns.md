# Context retrieval query — concerns

`confidence: INFERRED`

## Data integrity

- `dummyindex/context/domains/query.py:589-605` and `dummyindex/context/domains/query.py:670-691` — feature/member joins silently omit missing symbol IDs and optional unreadable feature records. Mixed-generation inputs can lose ranking signals or ranged citations without a degraded-result flag. Use a reconciled index when assessing retrieval quality.
- `dummyindex/context/domains/query.py:675-691` — citation lookup keys on symbol name. Multiple owned symbols sharing a name overwrite one another in symbol-map iteration order. Scores remain deterministic for identical inputs, but reordering colliding records can change the cited path. Unique symbol IDs remain the stronger citation identity.

## Security

- `dummyindex/context/domains/query.py:589-593`, `dummyindex/context/domains/query.py:617-637`, `dummyindex/context/domains/query.py:694-723`. An index with a forged absolute or parent-traversing feature ID redirects feature-record and Markdown reads outside the context directory. Matching external prose can reach output. Resolving the context root does not confine these child joins. Existing mitigation is the owner-controlled local-index trust boundary. No feature-ID containment check is enforced here. Read-only operation avoids writes, not unintended reads.
- `dummyindex/context/domains/query.py:284-289`, `dummyindex/context/domains/query.py:380-399`, `dummyindex/context/domains/query.py:549-605` — Explicit query/top-K/output limits reject oversized requests and preserve complete bounded results. They do not cap the index, symbol-map or Markdown bytes loaded before rendering. So a hostile oversized local index can still exhaust resources. Treat shared indexes as untrusted artifacts until inspected. Optional parse fallbacks are not arbitrary-schema validation. The former shell-length-only bound and every-parse-is-guarded claims are obsolete.

## Product surface

- **A small byte allowance removes every ranked match** — the byte guard can return `matches=()` with `truncated=True`. Markdown then says no feature matched, and the CLI exits 1. JSON preserves the truncation distinction. The empty Markdown result does not distinguish clipping from a genuine miss (`dummyindex/context/domains/query.py:380-399`, `dummyindex/context/domains/query.py:755-769`, `dummyindex/context/cli/query.py:123`).
- **Raising only `--budget` to recover clipped results** — estimated-token and byte allowances are independent. Whole matches are removed at the byte cap. A larger token budget alone cannot restore them. Nonempty Markdown's generic “truncated by budget” label does not identify which cap was reached (`dummyindex/context/domains/query.py:380-399`, `dummyindex/context/domains/query.py:770-774`).
- **Navigating after source/index drift** — retrieval reads the current files without a freshness check. Unresolved member IDs contribute no symbol citation. A result can still appear normally while paths/ranges are stale or absent. Improved ranking does not refresh the index (`dummyindex/context/domains/query.py:312-335`, `dummyindex/context/domains/query.py:659-691`).
- **Interpreting a score as confidence** — scores are now floating weighted contributions with query/feature-dependent IDF and size normalization. They rank this query's candidates, not calibrated confidence or comparable quality across queries. Short substring hits remain possible (`dummyindex/context/domains/query.py:402-546`, `dummyindex/context/domains/query.py:777-789`).
