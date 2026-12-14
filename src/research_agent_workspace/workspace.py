"""Task records, coordinated publication, and handoff queries."""

from contextlib import contextmanager, closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import uuid

from .files import (
    WorkspaceError, assert_same_entry, canonical, check_office, checked_path, copy_new,
    ensure_directory, exclusive, file_version, fingerprint, managed_path, path_key, write_content,
)


SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY, agent TEXT NOT NULL, goal TEXT NOT NULL,
    predecessor TEXT REFERENCES tasks, started TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'active', finished TEXT, summary TEXT, handoff TEXT
);
CREATE TABLE IF NOT EXISTS task_files (
    task TEXT NOT NULL REFERENCES tasks, path TEXT NOT NULL, path_key TEXT NOT NULL,
    baseline TEXT, PRIMARY KEY (task, path_key)
);
CREATE TABLE IF NOT EXISTS locks (
    path_key TEXT PRIMARY KEY, task TEXT NOT NULL, path TEXT NOT NULL,
    FOREIGN KEY (task, path_key) REFERENCES task_files (task, path_key)
);
CREATE TABLE IF NOT EXISTS publications (
    seq INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE, task TEXT NOT NULL REFERENCES tasks,
    path TEXT NOT NULL, path_key TEXT NOT NULL, state TEXT NOT NULL, started TEXT NOT NULL,
    before TEXT, after TEXT, preimage TEXT, candidate TEXT, finished TEXT, reason TEXT
);
CREATE TABLE IF NOT EXISTS reviews (
    seq INTEGER PRIMARY KEY, task TEXT NOT NULL REFERENCES tasks, reviewer TEXT NOT NULL,
    verdict TEXT NOT NULL, notes TEXT NOT NULL, at TEXT NOT NULL, files TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS assets (
    seq INTEGER PRIMARY KEY, path TEXT NOT NULL, path_key TEXT NOT NULL,
    kind TEXT NOT NULL, access TEXT NOT NULL, source TEXT NOT NULL, method TEXT NOT NULL,
    version TEXT NOT NULL, inputs TEXT NOT NULL, at TEXT NOT NULL
);
PRAGMA user_version=1;
"""


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def pack(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def unpack_row(row, *json_columns: str) -> dict:
    result = dict(row)
    for column in json_columns:
        if result[column] is not None:
            result[column] = json.loads(result[column])
    return result


def nonempty(value: str, label: str) -> str:
    value = value.strip()
    if not value:
        raise WorkspaceError(f"{label} is required")
    return value


class Workspace:
    def __init__(self, root: Path):
        self.root = root.resolve()

    @contextmanager
    def connect(self, *, create: bool = False, write: bool = False):
        db = checked_path(self.root, ".raws/state.sqlite3")
        if not create and not db.is_file():
            raise WorkspaceError("Workspace not initialized. Run init in the intended project directory.")
        mode = "rwc" if create else "rw"
        with closing(sqlite3.connect(f"{db.as_uri()}?mode={mode}", uri=True, timeout=10)) as conn:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA synchronous=FULL")
            if not create and conn.execute("PRAGMA user_version").fetchone()[0] != 1:
                raise WorkspaceError("Unsupported workspace schema")
            with conn:
                conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield conn

    def init(self) -> dict:
        self.root.mkdir(parents=True, exist_ok=True)
        ensure_directory(self.root, ".raws/tasks")
        db = checked_path(self.root, ".raws/state.sqlite3")
        if not db.exists():
            with self.connect(create=True) as conn:
                conn.executescript("BEGIN IMMEDIATE;\n" + SCHEMA + "\nCOMMIT;")
        with self.connect():
            pass
        context = checked_path(self.root, ".raws/context.md")
        try:
            with context.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write("# Shared research context\n\nRecord goals, evidence and open questions here.\n")
        except FileExistsError:
            pass
        return {"root": str(self.root), "context": ".raws/context.md", "schema": 1}

    def _task(self, conn, task: str, agent: str | None = None):
        if not re.fullmatch(r"[a-f0-9]{32}", task):
            raise WorkspaceError("Invalid task ID")
        row = conn.execute("SELECT * FROM tasks WHERE id=?", (task,)).fetchone()
        if row is None:
            raise WorkspaceError(f"Unknown task: {task}")
        if agent is not None and row["agent"] != agent:
            raise WorkspaceError("Task belongs to a different agent label")
        return row

    def _active(self, conn, task: str, agent: str):
        row = self._task(conn, task, agent)
        if row["state"] != "active":
            raise WorkspaceError(f"Task already ended as {row['state']}")
        return row

    def _stage(self, task: str, relative: str) -> str:
        return f".raws/tasks/{task}/stage/{relative}"

    @contextmanager
    def _operation(self, task: str, agent: str):
        with self.connect() as conn:
            self._task(conn, task, agent)
        with exclusive(checked_path(self.root, f".raws/tasks/{task}/operation")):
            yield

    def begin(self, agent: str, goal: str, files: list[str], predecessor: str | None) -> dict:
        agent, goal = nonempty(agent, "Agent"), nonempty(goal, "Goal")
        paths = [managed_path(self.root, item, write=True) for item in files]
        keys = [path_key(relative) for relative, _ in paths]
        if len(keys) != len(set(keys)):
            raise WorkspaceError("File paths have duplicate portable names")
        task = uuid.uuid4().hex
        stages = []
        with self.connect(write=True) as conn:
            if predecessor and self._task(conn, predecessor)["state"] == "active":
                raise WorkspaceError("Predecessor must be closed before handoff")
            for key in keys:
                owner = conn.execute(
                    "SELECT locks.path, locks.task, tasks.agent FROM locks JOIN tasks ON tasks.id=locks.task WHERE path_key=?",
                    (key,),
                ).fetchone()
                if owner:
                    raise WorkspaceError(f"Locked by {owner['agent']} ({owner['task']}): {owner['path']}")
            conn.execute(
                "INSERT INTO tasks(id,agent,goal,predecessor,started) VALUES (?,?,?,?,?)",
                (task, agent, goal, predecessor, timestamp()),
            )
            folder = ensure_directory(self.root, f".raws/tasks/{task}")
            with (folder / "operation").open("xb"):
                pass
            for (relative, path), key in zip(paths, keys):
                stage = self._stage(task, relative)
                ensure_directory(self.root, stage.rsplit("/", 1)[0])
                stage_path = checked_path(self.root, stage)
                check_office(path)
                baseline = None
                if path.exists():
                    with exclusive(path) as source:
                        baseline = copy_new(source, stage_path)
                conn.execute(
                    "INSERT INTO task_files VALUES (?,?,?,?)",
                    (task, relative, key, pack(baseline)),
                )
                conn.execute("INSERT INTO locks VALUES (?,?,?)", (key, task, relative))
                stages.append({"path": relative, "stage": stage, "baseline": baseline})
        return {"id": task, "agent": agent, "state": "active", "files": stages}

    def _planned_file(self, conn, task: str, agent: str, path: str):
        self._active(conn, task, agent)
        key = path_key(canonical(path))
        row = conn.execute(
            """SELECT task_files.* FROM task_files JOIN locks USING(task,path_key)
               WHERE task_files.task=? AND task_files.path_key=?""", (task, key),
        ).fetchone()
        if row is None:
            raise WorkspaceError("File was not claimed by this task")
        if conn.execute(
            "SELECT 1 FROM publications WHERE task=? AND state='prepared'", (task,),
        ).fetchone():
            raise WorkspaceError("Unresolved publication. Inspect status and recover first.")
        if conn.execute(
            "SELECT 1 FROM publications WHERE task=? AND path_key=? AND state='published'", (task, key),
        ).fetchone():
            raise WorkspaceError("Already published by this task")
        return row

    def _record(self, **entry) -> None:
        fields = (
            "id", "task", "path", "path_key", "state", "started", "before", "after",
            "preimage", "candidate", "finished", "reason",
        )
        values = [entry.get(field) for field in fields]
        values[6] = pack(values[6])
        values[7] = pack(values[7])
        with self.connect(write=True) as conn:
            conn.execute(
                """INSERT INTO publications
                   (id,task,path,path_key,state,started,before,after,preimage,candidate,finished,reason)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""", values,
            )

    def _end_publication(self, publication: str, state: str, reason: str | None = None) -> dict:
        with self.connect(write=True) as conn:
            conn.execute(
                "UPDATE publications SET state=?,finished=?,reason=? WHERE id=? AND state='prepared'",
                (state, timestamp(), reason, publication),
            )
            row = conn.execute("SELECT * FROM publications WHERE id=?", (publication,)).fetchone()
        return unpack_row(row, "before", "after")

    def publish(self, task: str, agent: str, path: str) -> dict:
        with self._operation(task, agent):
            with self.connect() as conn:
                plan = self._planned_file(conn, task, agent, path)
            publication = uuid.uuid4().hex
            relative = plan["path"]
            entry = {
                "id": publication, "task": task, "path": relative, "path_key": plan["path_key"],
                "started": timestamp(), "before": json.loads(plan["baseline"]), "state": "prepared",
            }
            try:
                self._publish(entry)
            except (OSError, WorkspaceError) as error:
                with self.connect() as conn:
                    prepared = conn.execute("SELECT 1 FROM publications WHERE id=?", (publication,)).fetchone()
                if not prepared:
                    self._record(**(entry | {"state": "blocked", "finished": timestamp(), "reason": str(error)}))
                elif isinstance(error, FileExistsError) and entry["before"] is None:
                    self._end_publication(publication, "blocked", "File appeared before installation")
                raise
            return self._end_publication(publication, "published")

    def _publish(self, entry: dict) -> None:
        relative, path = managed_path(self.root, entry["path"], write=True)
        stage = checked_path(self.root, self._stage(entry["task"], relative))
        check_office(path)
        check_office(stage)
        shelf = f".raws/tasks/{entry['task']}/publications/{entry['id']}"
        stored = ensure_directory(self.root, shelf)
        candidate = stored / "candidate"
        with exclusive(stage) as stream:
            entry["after"] = copy_new(stream, candidate)
        entry["candidate"] = f"{shelf}/candidate"
        before = entry["before"]

        if before is None:
            if path.exists():
                raise WorkspaceError(f"Conflict: a file now exists at {relative}")
            temporary = stored / "install"
            with candidate.open("rb") as stream:
                copy_new(stream, temporary)
            self._record(**entry)
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                _, path = managed_path(self.root, relative, write=True)
                if os.name == "nt":
                    os.rename(temporary, path)
                else:
                    os.link(temporary, path)
            finally:
                temporary.unlink(missing_ok=True)
            if file_version(path) != entry["after"]:
                raise WorkspaceError("Installed bytes changed before verification")
            return

        with exclusive(path) as target:
            if fingerprint(target) != before:
                raise WorkspaceError(f"Conflict: file bytes changed after claim: {relative}")
            preimage = stored / "before"
            if copy_new(target, preimage) != before:
                raise WorkspaceError(f"Conflict: file changed during backup: {relative}")
            entry["preimage"] = f"{shelf}/before"
            self._record(**entry)
            assert_same_entry(path, target)
            write_content(candidate, target)
            assert_same_entry(path, target)
            if fingerprint(target) != entry["after"]:
                raise WorkspaceError("Written bytes failed verification")

    def recover(self, task: str, agent: str, publication: str, keep: str) -> dict:
        with self._operation(task, agent):
            with self.connect() as conn:
                self._active(conn, task, agent)
                row = conn.execute(
                    "SELECT * FROM publications WHERE task=? AND id=? AND state='prepared'",
                    (task, publication),
                ).fetchone()
                if row is None:
                    raise WorkspaceError("No prepared publication matches this task")
            relative, target = managed_path(self.root, row["path"], write=True)
            expected = json.loads(row[keep])
            if file_version(target) != expected:
                raise WorkspaceError(f"Recovery requires the recorded {keep} content at {relative}")
            state = "published" if keep == "after" else "abandoned"
            return self._end_publication(publication, state, f"Operator verified {keep} bytes")

    def finish(self, task: str, agent: str, outcome: str, summary: str, handoff: str) -> dict:
        with self._operation(task, agent):
            with self.connect(write=True) as conn:
                self._active(conn, task, agent)
                pending = conn.execute(
                    "SELECT 1 FROM publications WHERE task=? AND state='prepared'", (task,),
                ).fetchone()
                if pending:
                    raise WorkspaceError("Task has an unresolved publication")
                if outcome == "done":
                    incomplete = conn.execute(
                        """SELECT path FROM task_files f WHERE task=? AND NOT EXISTS
                           (SELECT 1 FROM publications p WHERE p.task=f.task
                            AND p.path_key=f.path_key AND p.state='published')""",
                        (task,),
                    ).fetchone()
                    if incomplete:
                        raise WorkspaceError(f"Declared file not published: {incomplete['path']}")
                conn.execute(
                    "UPDATE tasks SET state=?,finished=?,summary=?,handoff=? WHERE id=?",
                    (outcome, timestamp(), nonempty(summary, "Summary"), handoff, task),
                )
                conn.execute("DELETE FROM locks WHERE task=?", (task,))
        return self.status(task)["tasks"][0]

    def status(self, task: str | None = None, limit: int = 20) -> dict:
        with self.connect() as conn:
            rows = [self._task(conn, task)] if task else conn.execute(
                "SELECT * FROM tasks ORDER BY COALESCE(finished,started) DESC,id LIMIT ?", (limit or -1,),
            )
            tasks = []
            for row in rows:
                details = dict(row)
                key = row["id"]
                details["files"] = [
                    {"path": f["path"], "stage": self._stage(key, f["path"]), "baseline": json.loads(f["baseline"])}
                    for f in conn.execute("SELECT * FROM task_files WHERE task=? ORDER BY path", (key,))
                ]
                details["publications"] = [
                    unpack_row(p, "before", "after") for p in conn.execute(
                        "SELECT * FROM publications WHERE task=? ORDER BY seq", (key,),
                    )
                ]
                details["reviews"] = [
                    unpack_row(r, "files") for r in conn.execute("SELECT * FROM reviews WHERE task=? ORDER BY seq", (key,))
                ]
                if any(p["state"] == "prepared" for p in details["publications"]):
                    details["state"] = "review-required"
                tasks.append(details)
        return {"tasks": tasks}

    def locks(self) -> dict:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT locks.path,locks.task,tasks.agent,tasks.started FROM locks JOIN tasks ON tasks.id=locks.task ORDER BY locks.path",
            )
            return {"locks": [dict(row) for row in rows]}

    def resume(self, task: str | None) -> dict:
        item = self.status(task) if task else self.status(limit=10)
        if task and item["tasks"][0]["predecessor"]:
            item["predecessor"] = self.status(item["tasks"][0]["predecessor"])["tasks"][0]
        context = checked_path(self.root, ".raws/context.md").read_text(encoding="utf-8")
        return {"context": context, **item, **self.locks()}

    def review(self, task: str, reviewer: str, verdict: str, notes: str) -> dict:
        reviewer = nonempty(reviewer, "Reviewer")
        notes = nonempty(notes, "Review notes")
        with self.connect(write=True) as conn:
            author = self._task(conn, task)
            if author["state"] != "done" or reviewer.casefold() == author["agent"].casefold():
                raise WorkspaceError("Review requires a completed task and a different reviewer label")
            outputs = []
            for row in conn.execute(
                "SELECT path,after FROM publications WHERE task=? AND state='published' ORDER BY seq", (task,),
            ):
                relative, path = managed_path(self.root, row["path"])
                expected = json.loads(row["after"])
                if file_version(path) != expected:
                    raise WorkspaceError(f"Review target has drifted: {relative}")
                outputs.append({"path": relative, "version": expected})
            if not outputs:
                raise WorkspaceError("Task has no published file to review")
            review_time = timestamp()
            conn.execute(
                "INSERT INTO reviews(task,reviewer,verdict,notes,at,files) VALUES (?,?,?,?,?,?)",
                (task, reviewer, verdict, notes, review_time, pack(outputs)),
            )
        return {"task": task, "reviewer": reviewer, "verdict": verdict, "at": review_time, "files": outputs}
