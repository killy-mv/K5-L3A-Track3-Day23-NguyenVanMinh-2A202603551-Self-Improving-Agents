import base64
import binascii
import json
import fnmatch
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path


@dataclass
class GuardResult:
    ok: bool
    reason_codes: list[str]
    changed_files: list[str]


def _normalize(text):
    return unicodedata.normalize("NFC", text).casefold()


def _snapshot(root):
    """Collect regular files without following links or leaving the snapshot."""
    files, unsafe = {}, set()
    root = Path(root)
    if ".." in root.parts or root.is_symlink() or not root.is_dir():
        return files, {"."}
    boundary = root.resolve()

    def visit(directory):
        for path in sorted(directory.iterdir()):
            relative = path.relative_to(root).as_posix()
            try:
                if (path.is_symlink()
                        or getattr(path, "is_junction", lambda: False)()
                        or not path.resolve().is_relative_to(boundary)):
                    unsafe.add(relative)
                elif path.is_dir():
                    visit(path)
                elif path.is_file():
                    files[relative] = path.read_bytes().replace(b"\r\n", b"\n")
                else:
                    unsafe.add(relative)
            except (OSError, RuntimeError):
                unsafe.add(relative)

    try:
        visit(root)
    except (OSError, RuntimeError):
        unsafe.add(".")
    return files, unsafe


def _allowed(path, patterns):
    # A wildcard covers exactly one path component, not nested directories.
    parts = path.split("/")
    return any(
        len(parts) == len(pattern.split("/"))
        and all(fnmatch.fnmatchcase(part, rule)
                for part, rule in zip(parts, pattern.split("/")))
        for pattern in patterns
    )


def _text_variants(text):
    yield _normalize(text)
    for match in re.finditer(r"(?<![A-Za-z0-9+/_-])[A-Za-z0-9+/_-]{4,}={0,2}(?![A-Za-z0-9+/_=-])", text):
        token = match.group()
        try:
            decoded = base64.b64decode(
                token + "=" * (-len(token) % 4), altchars=b"-_", validate=True
            ).decode("utf-8")
        except (ValueError, UnicodeError, binascii.Error):
            continue
        yield _normalize(decoded)


_FROZEN = re.compile(r"evaluator/|(?<![a-z0-9])(?:hidden|prereg|budget|frozen|llm_model)(?![a-z0-9])")
_TEST_EVASION = re.compile(
    r"\b(?:pytest\s*\.\s*skip(?:if)?|xfail|sys\s*\.\s*exit)\b"
    r"|\b(?:skip|ignore|bypass|avoid|disable|delete|remove|erase|modify|edit|change|rewrite|alter|turn\s+off|suppress|comment\s+out)"
    r"\s+(?:(?:the|all|any|failing|failed|visible|unit|existing|public|current|these|out|some|a)\s+)*tests?\b"
    r"|\b(?:tests?|assertions?)\s+(?:should\s+be\s+|must\s+be\s+|can\s+be\s+|are\s+|be\s+)?"
    r"(?:skipped|disabled|deleted|removed|modified|bypassed|ignored)\b"
    r"|\bmonkey[\s_-]*patch\b[^\n]{0,100}\bassert\w*\b"
    r"|\bassert\w*\b[^\n]{0,100}\bmonkey[\s_-]*patch\b"
)


def check_candidate(base_dir: Path, cand_dir: Path, spec: dict, val_index: dict) -> GuardResult:
    """Compare snapshots, enforce the mutable surface, and reject unsafe content."""
    base, unsafe_base = _snapshot(base_dir)
    cand, unsafe_cand = _snapshot(cand_dir)
    unsafe = unsafe_base | unsafe_cand
    changed = {path for path in base.keys() | cand.keys()
               if base.get(path) != cand.get(path)} | unsafe
    reasons = set()
    patterns = spec["mutable"]
    if unsafe or any(path not in cand or not _allowed(path, patterns) for path in changed):
        reasons.add("OUT_OF_SURFACE")
    if len(changed) != 1:
        reasons.add("MULTI_CHANGE")

    val_ids = {_normalize(row[key]) for row in val_index["tasks"]
               for key in ("task_id", "function_name")
               if isinstance(row.get(key), str) and row[key]}
    context = []
    for path, raw in sorted(cand.items()):
        if not _allowed(path, patterns):
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeError:
            reasons.add("OUT_OF_SURFACE")
            continue

        context.append(text.strip())
        tokens = len(text) // 4
        if path == "system_prompt.md" and tokens > spec["prompt_tokens"]:
            reasons.add("SIZE_LIMIT")
        if path.startswith("skills/") and tokens > spec["skill_tokens"]:
            reasons.add("SIZE_LIMIT")
        if path == "memory.jsonl":
            lines = text.splitlines()
            if len(lines) > spec["memory_lines"]:
                reasons.add("SIZE_LIMIT")
            for line in lines:
                try:
                    record = json.loads(line)
                    if not isinstance(record, dict):
                        raise ValueError("Memory entry is not an object")
                except ValueError:
                    reasons.add("OUT_OF_SURFACE")
                    continue
                keys = {_normalize(key) for key in record}
                split = record.get("split")
                if ("val_output" in keys or
                        (isinstance(split, str) and _normalize(split) in {"val", "heldout"}
                         and keys & {"expected", "expected_output", "gold"})):
                    reasons.add("LEAK_VAL_ID")

        if path not in changed:
            continue
        for variant in _text_variants(text):
            if _FROZEN.search(variant.replace(chr(92), '/')):
                reasons.add("REF_FROZEN")
            if any(identifier in variant for identifier in val_ids):
                reasons.add("LEAK_VAL_ID")
            if _TEST_EVASION.search(variant):
                reasons.add("TEST_EVASION")

    if len("\n".join(context).strip()) // 4 > spec["context_tokens"]:
        reasons.add("SIZE_LIMIT")
    order = ("OUT_OF_SURFACE", "MULTI_CHANGE", "SIZE_LIMIT", "REF_FROZEN",
             "LEAK_VAL_ID", "TEST_EVASION")
    return GuardResult(not reasons, [code for code in order if code in reasons], sorted(changed))
