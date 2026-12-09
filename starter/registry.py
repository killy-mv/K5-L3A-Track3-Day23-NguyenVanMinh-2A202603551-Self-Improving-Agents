import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from harness.contracts import atomic_text, file_hash, read_json, tree_hash, write_json
from harness.registry_ops import ReleaseBlocked, smoke, smoke_label, snapshot
from tools import lock as candidate_lock


def _require_smoke(result):
    if (not isinstance(result, dict) or result.get("passed") != 3
            or result.get("total") != 3):
        raise ReleaseBlocked("Smoke phải đạt 3/3")
    return smoke_label(result)


def release(version: str, gate_report: Path, lock: Path, approve: bool) -> dict:
    """Publish a verified, approved candidate only after a successful smoke run."""
    if approve is not True or version != "v1":
        raise ReleaseBlocked("Cần phê duyệt tường minh và phiên bản v1")
    try:
        lock = Path(lock)
        workspace = lock.parent.parent.resolve()
        registry = workspace / "versions"
        locked = candidate_lock.verify(workspace, lock)
        report = read_json(gate_report)
        if (report["decision"] != "ACCEPT" or type(report["exit_code"]) is not int
                or report["exit_code"] != 0 or report["lock_hash"] != file_hash(lock)
                or report["cand_hash"] != locked["cand_hash"]
                or report["prereg_hash"] != locked["prereg_hash"]):
            raise ReleaseBlocked("Gate không ACCEPT hoặc không khớp khóa")

        source = candidate_lock.candidate_path(workspace, locked["candidate"])
        destination = registry / version
        with TemporaryDirectory(prefix=".release-", dir=registry) as folder:
            staged = Path(folder) / version
            shutil.copytree(source, staged)
            state = read_json(staged / "state.json")
            if state["state_schema"] != 1 or state["trace_schema"] != 1:
                raise ReleaseBlocked("Schema state không tương thích")
            state["memory_sha256"] = file_hash(staged / "memory.jsonl")
            write_json(staged / "state.json", state)
            expected_hash = tree_hash(staged)
            if destination.exists() or destination.is_symlink():
                if tree_hash(destination) != expected_hash:
                    raise ReleaseBlocked("Snapshot v1 đã tồn tại nhưng khác checksum")
            label = _require_smoke(smoke(staged, workspace))
            if tree_hash(staged) != expected_hash:
                raise ReleaseBlocked("Snapshot thay đổi trong smoke")
            if not destination.exists():
                staged.rename(destination)
            if tree_hash(destination) != expected_hash:
                raise ReleaseBlocked("Checksum snapshot không khớp")
            write_json(registry / f"{version}.sha256.json", {"snapshot_hash": expected_hash})
            snapshot(registry, version)
            atomic_text(registry / "ACTIVE", version + "\n")
        return {"active": version, "smoke": label, "snapshot_hash": expected_hash}
    except ReleaseBlocked:
        raise
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        raise ReleaseBlocked(f"Không thể release: {exc}") from exc


def rollback(to: str, registry_dir: Path) -> dict:
    """Verify and smoke-test a target before atomically restoring ACTIVE."""
    try:
        registry_dir = Path(registry_dir)
        path, state = snapshot(registry_dir, to)
        label = _require_smoke(smoke(path))
        path, state = snapshot(registry_dir, to)
        outcome = {"active": to, "smoke": label, "state_restored": True,
                   "state_sha256": file_hash(path / "state.json"),
                   "memory_sha256": state["memory_sha256"]}
        active = registry_dir / "ACTIVE"
        if active.read_text(encoding="utf-8").strip() != to:
            atomic_text(active, to + "\n")
        return outcome
    except ReleaseBlocked:
        raise
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        raise ReleaseBlocked(f"Không thể rollback: {exc}") from exc
