# Audit closeout recipe

Finalize the report first. Then give every workspace file a specific,
nonempty `discarded` reason. The script uses only the standard library.

Save the code outside the workspace. Run it from the project root:

```text
python prepare-audit-closeout.py .context/audits/<slug> audit-input.json closeout-manifest.json
```

```python
import hashlib, json, os, sys
from pathlib import Path

root = Path.cwd().resolve()


def local(raw):
    path = Path(raw)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"path must stay inside project: {raw}")
    path = root / path
    current = root
    for component in path.relative_to(root).parts:
        current = current / component
        if current.is_symlink() or getattr(current, "is_junction", lambda: False)():
            raise ValueError(f"link or junction refused: {current}")
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"path escapes project: {raw}")
    return path


workspace, source, output = (local(arg) for arg in sys.argv[1:4])
if (
    len(sys.argv) != 4
    or len(workspace.relative_to(root).parts) != 3
    or workspace.relative_to(root).parts[:2] != (".context", "audits")
):
    raise ValueError("usage: script .context/audits/<slug> input.json output.json")
if not workspace.is_dir() or source == workspace or workspace in source.parents:
    raise ValueError("workspace must exist; input must be outside it")
if (
    output == workspace
    or workspace in output.parents
    or output.exists()
    or not output.parent.is_dir()
):
    raise ValueError("output must be a new file outside the workspace")
files = []
for base, dirs, names in os.walk(workspace, followlinks=False):
    for name in dirs + names:
        path = Path(base) / name
        if (
            path.is_symlink()
            or getattr(path, "is_junction", lambda: False)()
            or not path.resolve().is_relative_to(workspace.resolve())
        ):
            raise ValueError(f"symbolic link or escaping entry refused: {path}")
        if path.is_file():
            files.append(path)
reviewed = {
    p.relative_to(workspace).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
    for p in sorted(files)
}
data = json.loads(source.read_text(encoding="utf-8"))
if not isinstance(data, dict) or set(data) != {"discarded"}:
    raise ValueError("input needs only discarded")
reasons = data["discarded"]
if (
    not isinstance(reasons, dict)
    or set(reasons) != set(reviewed)
    or any(not isinstance(v, str) or not v.strip() for v in reasons.values())
):
    raise ValueError("give every workspace file its own nonempty review reason")
manifest = {
    "state": "implemented",
    "reviewed_files": dict(sorted(reviewed.items())),
    "transfers": [],
    "discarded": dict(sorted(reasons.items())),
}
with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(manifest, stream, indent=2, sort_keys=True)
    stream.write("\n")
print(output)
```

Input:

```json
{
  "discarded": {
    "catalog.json": "Reviewed catalog; no durable lesson",
    "findings/reviewer.md": "Reviewed; no separate finding",
    "report.md": "Final report retained for the user"
  }
}
```

Missing or unknown dispositions, symlinks, escaping paths, or existing output fail. After CLI rejection, re-review. Never auto-refresh hashes or reasons.
