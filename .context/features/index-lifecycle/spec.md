# Index lifecycle and coverage

Build navigation from source. Repair it and keep authored context.

- The saved scan scope differs from the output root. A linked `.context/` directory fails before any write.
- Maps and tree follow current source. A `source-stale` label marks annotations whose source changed.
- `naming.json` lists name exceptions. `coverage.json` lists source files with owners.
- A refresh never re-clusters. The version stamp moves last, after required artifacts.
- `context upgrade` brings an older index forward. Each step runs on its own. The stamp moves only when no step failed.
- A verified feature has a committed `basis.json` with hashes of its owned files and docs. It drifts on content.
- `reconcile-stamp --feature` records a basis. It refuses when owned files changed but no core doc did, unless acked.
- A bare `reconcile-stamp` moves the anchor only when no feature drifts or awaits enrichment and no file lacks an owner.
- An orphaned anchor needs `--feature` or `--to` for features without a basis.
