import json
from collections import defaultdict
from dataclasses import dataclass


class SplitError(ValueError):
    pass


@dataclass
class Cluster:
    key: str
    task_ids: list[str]
    evidence: list[dict]
    hypothesis: str = ""
    split: str = "dev"


def load_dev_trace(path: str) -> list[dict]:
    """Đọc tệp UTF-8 JSONL tại path, trả danh sách object theo thứ tự tệp.

    Bỏ dòng trắng, tệp rỗng cho danh sách rỗng. Một dòng thiếu split hoặc
    có split khác dev làm hỏng cả lượt đọc và gây SplitError. Tệp thiếu gây
    OSError, JSON lỗi gây ValueError. Ví dụ 2 dòng dev và 1 dòng trắng cho 2 row.

    Xem docs/GUIDE.md § CP1, docs/CONTRACTS.md § Tác vụ và trace.
    """
    rows = []
    with open(path, encoding="utf-8") as trace:
        for line_number, line in enumerate(trace, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict) or row.get("split") != "dev":
                raise SplitError(f"Expected dev trace at line {line_number}")
            rows.append(row)
    return rows


def cluster_failures(rows: list[dict], min_size: int = 3) -> list[Cluster]:
    """Nhận trace dev và kích thước cụm tối thiểu, trả các Cluster tất định.

    Cụm dùng khóa family:tag đầu tiên, chỉ gồm tác vụ trượt, tính task_id
    duy nhất. Evidence lưu tối thiểu 2 event test_result thật dưới dạng
    {task_id, split, event}. hypothesis ban đầu rỗng. Loại cụm nhỏ hoặc
    thiếu evidence. Từ chối split khác dev bằng SplitError và min_size < 1
    bằng ValueError. Ví dụ 3 tác vụ cùng họ và tag đủ evidence tạo 1 cụm
    với min_size=3, còn 2 tác vụ tạo 0 cụm.

    Xem docs/GUIDE.md § CP1, docs/CONTRACTS.md § Hàm học viên.
    """
    if min_size < 1:
        raise ValueError("min_size must be at least 1")

    groups = defaultdict(list)
    for row in rows:
        if not isinstance(row, dict) or row.get("split") != "dev":
            raise SplitError("Expected dev trace")
        if row.get("passed") is not False or not row.get("failed_tags"):
            continue
        key = f"{row['family']}:{row['failed_tags'][0]}"
        groups[key].append(row)

    clusters = []
    for key, members in sorted(groups.items()):
        task_ids = sorted({row["task_id"] for row in members})
        if len(task_ids) < min_size:
            continue
        evidence = []
        seen = set()
        for row in sorted(members, key=lambda item: item["task_id"]):
            for event in row.get("events", []):
                if event.get("type") != "test_result":
                    continue
                record = {"task_id": row["task_id"], "split": "dev", "event": event}
                identity = json.dumps(record, sort_keys=True, ensure_ascii=False)
                if identity not in seen:
                    seen.add(identity)
                    evidence.append(record)
        if len(evidence) >= 2:
            clusters.append(Cluster(key=key, task_ids=task_ids, evidence=evidence))
    return clusters
