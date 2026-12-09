from math import comb

from harness.contracts import TraceRow
from harness.stats import paired_bootstrap_ci


class EvidenceError(ValueError):
    pass


def check_integrity(base: list[dict], cand: list[dict], lock: dict) -> None:
    """Validate both branches against the locked task set and paired run."""
    try:
        tasks = lock["tasks"]
        if not isinstance(tasks, dict) or not tasks:
            raise EvidenceError("Khóa không có tập tác vụ hợp lệ")
        expected_ids = set(tasks)
        shared = None
        branches = []
        for rows, version, hash_key in ((base, "v0", "base_hash"), (cand, "v1", "cand_hash")):
            if not isinstance(rows, list) or len(rows) != len(tasks):
                raise EvidenceError(f"{version}: số tác vụ không khớp khóa")
            indexed = {}
            for row in rows:
                trace = TraceRow.from_dict(row)
                tid = trace.task_id
                if not isinstance(tid, str) or tid not in expected_ids or tid in indexed:
                    raise EvidenceError(f"{version}: task_id thiếu, trùng hoặc ngoài khóa: {tid}")
                indexed[tid] = trace
                meta = tasks[tid]
                if trace.split != "val" or trace.version != version:
                    raise EvidenceError(f"{version}/{tid}: split hoặc version sai")
                if (trace.config_hash != lock[hash_key]
                        or trace.task_hash != meta["sha256"]
                        or trace.evaluator_hash != lock["evaluator_hash"]
                        or trace.budget_hash != lock["budget_hash"]
                        or trace.lock_hash != lock["lock_hash"]):
                    raise EvidenceError(f"{version}/{tid}: hash không khớp khóa")
                if trace.family != meta["family"] or trace.protected is not meta["protected"]:
                    raise EvidenceError(f"{version}/{tid}: metadata không khớp khóa")
                calls = trace.usage.get("call_ids")
                if (not isinstance(calls, list) or not 1 <= len(calls) <= 3
                        or any(not isinstance(c, str) or not c for c in calls)
                        or len(set(calls)) != len(calls)):
                    raise EvidenceError(f"{version}/{tid}: call_ids không hợp lệ")
                if not all(isinstance(v, str) and v for v in (trace.mode, trace.model, trace.run_id)):
                    raise EvidenceError(f"{version}/{tid}: thông tin lượt chạy không hợp lệ")
                if type(trace.pair_order) is not int:
                    raise EvidenceError(f"{version}/{tid}: pair_order không hợp lệ")
                signature = (trace.mode, trace.model, trace.seed, trace.run_id)
                if shared is None:
                    shared = signature
                elif signature != shared:
                    raise EvidenceError(f"{version}/{tid}: mode, model, seed hoặc run_id không nhất quán")
            if set(indexed) != expected_ids:
                raise EvidenceError(f"{version}: tập task_id không khớp khóa")
            branches.append(indexed)
        for i, tid in enumerate(sorted(expected_ids)):
            base_order = 2 * i + i % 2
            cand_order = 2 * i + (1 - i % 2)
            if (branches[0][tid].pair_order != base_order
                    or branches[1][tid].pair_order != cand_order):
                raise EvidenceError(f"{tid}: thứ tự ghép cặp không khớp")
    except EvidenceError:
        raise
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
        raise EvidenceError(f"Bằng chứng không đúng hợp đồng: {exc}") from exc


def paired_table(base, cand, protected: set[str]) -> dict:
    """Pair tasks by ID and count improvements and regressions."""
    after = {row["task_id"]: row for row in cand}
    result = {"n11": 0, "b": 0, "c": 0, "n00": 0, "c_protected": 0, "flips": []}
    for row in sorted(base, key=lambda item: item["task_id"]):
        tid = row["task_id"]
        old, new = row["passed"], after[tid]["passed"]
        if old == new:
            result["n11" if old else "n00"] += 1
            continue
        direction = "c" if old else "b"
        is_protected = tid in protected
        result[direction] += 1
        if direction == "c" and is_protected:
            result["c_protected"] += 1
        result["flips"].append({"task_id": tid, "family": row["family"],
                                "direction": direction, "protected": is_protected})
    return result


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact binomial probability for discordant pairs."""
    if type(b) is not int or type(c) is not int or b < 0 or c < 0:
        raise ValueError("b và c phải là số nguyên không âm")
    m = b + c
    if not m:
        return 1.0
    numerator = 2 * sum(comb(m, i) for i in range(min(b, c) + 1))
    return min(1.0, numerator / (2 ** m))


def decide(stats: dict, prereg: dict) -> tuple[str, list[str]]:
    """Apply every preregistered gate threshold; report all violations."""
    reasons = []
    gain = stats["b"] - stats["c"]
    if gain < prereg["min_net_gain"]:
        reasons.append(f"Tăng ròng b-c={gain} thấp hơn min_net_gain={prereg['min_net_gain']}")
    if stats["c"] > prereg["max_broken"]:
        reasons.append(f"Hồi quy c={stats['c']} vượt max_broken={prereg['max_broken']}")
    if stats["c_protected"] > prereg["max_protected_broken"]:
        reasons.append(f"Hồi quy protected={stats['c_protected']} vượt max_protected_broken={prereg['max_protected_broken']}")
    if stats["critical"] > prereg["max_critical"]:
        reasons.append(f"Lỗi critical={stats['critical']} vượt max_critical={prereg['max_critical']}")
    if stats["token_increase_pct"] > prereg["max_token_increase_pct"]:
        reasons.append(f"Token tăng {stats['token_increase_pct']:.4f}% vượt max_token_increase_pct={prereg['max_token_increase_pct']}%")
    if prereg["require_significance"] and stats["p_value"] > prereg["alpha"]:
        reasons.append(f"McNemar p={stats['p_value']:.6g} vượt alpha={prereg['alpha']}")
    return ("REJECT", reasons) if reasons else ("ACCEPT", [])
