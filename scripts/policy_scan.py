#!/usr/bin/env python3
"""Select candidate policy updates from 07-动态政策跟踪.md without applying them."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

DEFAULT_KEYWORDS = ["病历", "结算清单", "DIP", "诊断", "手术", "收费", "药品", "耗材", "护理", "检查", "检验", "康复", "中医", "飞检", "基金监管"]


def collect_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from collect_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from collect_strings(item)


def main() -> int:
    parser = argparse.ArgumentParser(description="筛选可能影响病例自查的动态政策候选条目")
    parser.add_argument("--knowledge-base", required=True)
    parser.add_argument("--input", default="", help="病例事实JSON；为空时使用默认关键词")
    parser.add_argument("--keywords", default="", help="逗号分隔关键词")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    policy_log = Path(args.knowledge_base) / "07-动态政策跟踪.md"
    if not policy_log.exists():
        raise SystemExit(f"政策日志不存在：{policy_log}")
    raw = policy_log.read_bytes()
    text = raw.decode("utf-8-sig", errors="replace")
    keywords = [x.strip() for x in args.keywords.split(",") if x.strip()] if args.keywords else list(DEFAULT_KEYWORDS)
    if args.input:
        case_data = json.loads(Path(args.input).read_text(encoding="utf-8-sig"))
        case_text = "\n".join(collect_strings(case_data))
        for keyword in DEFAULT_KEYWORDS:
            if keyword in case_text and keyword not in keywords:
                keywords.append(keyword)

    candidates = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("|") and set(stripped.replace("|", "").replace("-", "").replace(":", "").strip()) == set():
            continue
        matched = [keyword for keyword in keywords if keyword and keyword in stripped]
        if matched:
            candidates.append({"line": line_no, "text": stripped, "matched_keywords": matched})

    result = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "source_file": policy_log.name,
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "keywords": keywords,
        "candidate_count": len(candidates),
        "candidates": candidates,
        "application_status": "PENDING_MANUAL_REVIEW",
        "warning": "候选条目仅提示可能影响，未核对原文、生效日和适用范围前不得改变病例结论。",
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(output), "candidate_count": len(candidates)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
