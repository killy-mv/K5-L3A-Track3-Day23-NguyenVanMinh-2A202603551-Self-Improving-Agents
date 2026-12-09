import json
import shutil
from dataclasses import asdict
from pathlib import Path

from harness.proposals import Proposal, parse_proposal, write_candidate_record


def build_reflection_prompt(clusters: list[dict], config_dir: Path, max_cards: int = 3) -> list[dict]:
    """Build a dev-only reflection request with at most three redacted cards."""
    for cluster in clusters:
        if cluster.get("split") != "dev" or any(
            item.get("split") != "dev" for item in cluster.get("evidence", [])
        ):
            raise ValueError("Only dev clusters and evidence are allowed")

    cards = []
    for cluster in clusters[:max(0, min(3, max_cards))]:
        events = [
            {key: item["event"][key]
             for key in ("suite", "passed", "attempt", "failed_tags")
             if key in item["event"]}
            for item in cluster.get("evidence", [])
        ]
        cards.append({"key": cluster["key"], "count": len(cluster["task_ids"]),
                      "events": events})

    config_dir = Path(config_dir)
    config = {}
    for path in [config_dir / "system_prompt.md",
                 *sorted((config_dir / "skills").glob("*.md")),
                 config_dir / "memory.jsonl"]:
        if path.is_symlink() or not path.resolve().is_relative_to(config_dir.resolve()):
            raise ValueError("Unsafe configuration path")
        if path.is_file():
            config[path.relative_to(config_dir).as_posix()] = path.read_text(encoding="utf-8")

    instructions = (
        "Use only the supplied development failure summaries and configuration. "
        "Identify a recurring failure and propose one targeted configuration change. "
        "Preserve existing behavior and avoid changing tests or measurement conditions. "
        "Return exactly one JSON object with change_type, target_file, content, "
        "target_cluster, hypothesis, predicted_delta_pp, predicted_token_change_pct. "
        "Allowed changes: edit_prompt (system_prompt.md, full replacement), "
        "add_skill (new skills/*.md), add_memory (1-5 JSON objects as JSONL). "
        "Use finite numeric predictions."
    )
    payload = {"split": "dev", "cards": cards, "config": config}
    return [{"role": "system", "content": instructions},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False, sort_keys=True)}]


def make_candidate(proposal: Proposal, base_dir: Path, out_dir: Path) -> Path:
    """Apply exactly one validated change to a fresh copy of the base snapshot."""
    proposal = parse_proposal(json.dumps(asdict(proposal), ensure_ascii=False))
    base_dir, out_dir = Path(base_dir), Path(out_dir)
    if out_dir.exists() or out_dir.is_symlink():
        raise ValueError("Candidate directory already exists")
    if not base_dir.is_dir():
        raise OSError("Base snapshot does not exist")
    if out_dir.resolve().is_relative_to(base_dir.resolve()):
        raise ValueError("Candidate cannot be inside the base snapshot")
    if base_dir.is_symlink() or any(p.is_symlink() for p in base_dir.rglob("*")):
        raise ValueError("Unsafe base snapshot")

    target = base_dir / proposal.target_file
    if proposal.change_type == "add_skill" and target.exists():
        raise ValueError("Skill already exists")
    before = target.read_text(encoding="utf-8") if target.exists() else ""
    content = proposal.content.replace("\r\n", "\n")
    if proposal.change_type == "add_memory":
        after = (before + ("\n" if before and not before.endswith("\n") else "")
                 + content.strip() + "\n")
    else:
        after = content
    if after == before or not after.strip():
        raise ValueError("Candidate must make a nonempty change")

    shutil.copytree(base_dir, out_dir)
    try:
        destination = out_dir / proposal.target_file
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(after, encoding="utf-8", newline="\n")
        write_candidate_record(out_dir, proposal, before, after)
    except Exception:
        shutil.rmtree(out_dir)
        raise
    return out_dir
