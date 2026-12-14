"""Local asset inventory and verification of recorded calculation inputs."""

from .files import WorkspaceError, file_version, managed_path, path_key
from .workspace import Workspace, nonempty, pack, timestamp, unpack_row


KINDS = ("raw", "data", "literature", "figure", "manuscript", "code", "other")
ACCESS = ("private", "public", "synthetic")


def register(
    workspace: Workspace, path: str, kind: str, access: str,
    source: str, method: str, inputs: list[str],
) -> dict:
    relative, location = managed_path(workspace.root, path)
    if inputs and not method.strip():
        raise WorkspaceError("Provide a method when recording derived inputs")
    if access == "public":
        source = nonempty(source, "Public source locator")
    output = file_version(location)
    if output is None:
        raise WorkspaceError(f"Asset does not exist: {relative}")
    seen = {path_key(relative)}
    provenance = []
    for name in inputs:
        item, input_location = managed_path(workspace.root, name)
        key = path_key(item)
        if key in seen:
            raise WorkspaceError(f"Repeated or self-referential input: {item}")
        seen.add(key)
        version = file_version(input_location)
        if version is None:
            raise WorkspaceError(f"Input does not exist: {item}")
        provenance.append({"path": item, "version": version})
    if file_version(location) != output:
        raise WorkspaceError("Asset changed during registration")
    recorded = {
        "path": relative, "kind": kind, "access": access, "source": source, "method": method,
        "version": output, "inputs": provenance, "at": timestamp(),
    }
    with workspace.connect(write=True) as conn:
        cursor = conn.execute(
            """INSERT INTO assets(path,path_key,kind,access,source,method,version,inputs,at)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (relative, path_key(relative), kind, access, source, method, pack(output), pack(provenance), recorded["at"]),
        )
        recorded["seq"] = cursor.lastrowid
    return recorded


def inventory(workspace: Workspace, history: bool = False) -> dict:
    query = "SELECT * FROM assets"
    if not history:
        query += " WHERE seq IN (SELECT MAX(seq) FROM assets GROUP BY path_key)"
    with workspace.connect() as conn:
        return {"assets": [unpack_row(row, "version", "inputs") for row in conn.execute(query + " ORDER BY seq DESC")]}


def verify(workspace: Workspace) -> dict:
    issues = []
    assets = inventory(workspace)["assets"]
    versions = {}
    for asset in assets:
        target = {"path": asset["path"], "version": asset["version"]}
        for item in [target, *asset["inputs"]]:
            name = item["path"]
            if name not in versions:
                _, path = managed_path(workspace.root, name)
                versions[name] = file_version(path)
            actual = versions[name]
            if actual != item["version"]:
                issues.append({
                    "asset": asset["path"], "path": name, "expected": item["version"],
                    "actual": actual, "state": "missing" if actual is None else "changed",
                })
    return {"ok": not issues, "checked": len(assets), "issues": issues}
