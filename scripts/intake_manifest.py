#!/usr/bin/env python3
"""Create a metadata-only manifest for manually uploaded case files."""

from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
from datetime import datetime
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def detect_record_type(name: str) -> str:
    text = name.lower()
    mapping = [
        ("首次病程", "首次病程记录"),
        ("首次病程记录", "首次病程记录"),
        ("出院记录", "出院记录"),
        ("结算清单", "结算清单"),
        ("医嘱", "医嘱单"),
        ("住院志", "住院志"),
        ("入院记录", "入院记录"),
        ("日常病程", "日常病程记录"),
        ("病程", "病程记录"),
        ("护理", "护理记录"),
        ("知情同意", "知情同意"),
        ("收费", "收费明细"),
        ("费用", "收费明细"),
        ("病案首页", "病案首页"),
        ("首页", "病案首页"),
        ("检查", "检查检验资料"),
        ("检验", "检查检验资料"),
        ("报告", "检查检验资料"),
    ]
    for key, value in mapping:
        if key in text:
            return value
    return "其他"


def main() -> int:
    parser = argparse.ArgumentParser(description="生成人工上传病例资料清单（只读取元数据和哈希）")
    parser.add_argument("--case-id", required=True)
    parser.add_argument("--output", required=True, help="输出目录")
    parser.add_argument("--region", default="湖北省黄冈市")
    parser.add_argument("--hospital-level", default="一级医院")
    parser.add_argument("--service-period", default="待填")
    parser.add_argument("--policy-log", default="")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()

    policy_log = Path(args.policy_log).expanduser() if args.policy_log else None
    if policy_log is not None and not policy_log.is_file():
        raise SystemExit(f"政策日志不存在：{policy_log}")

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    files = []
    for index, raw in enumerate(sorted(args.files), start=1):
        path = Path(raw).expanduser().resolve()
        if not path.is_file():
            raise SystemExit(f"文件不存在：{path}")
        files.append(
            {
                "source_id": f"S{index:03d}",
                "original_name": path.name,
                "format": path.suffix.lower().lstrip(".") or mimetypes.guess_extension(path.stat().st_mtime and "application/octet-stream") or "unknown",
                "size_bytes": path.stat().st_size,
                "sha256": sha256_file(path),
                "record_type": detect_record_type(path.name),
                "extraction_status": "NOT_PROCESSED",
                "coverage": {},
                "privacy_action": "PENDING",
            }
        )

    manifest = {
        "case_id": args.case_id,
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "region": args.region,
        "hospital_level": args.hospital_level,
        "service_period": args.service_period,
        "policy_snapshot": (
            {
                "date": datetime.now().astimezone().date().isoformat(),
                "sha256": sha256_file(policy_log),
                "source_file": str(policy_log.resolve()),
                "status": "CONFIGURED",
            }
            if policy_log is not None
            else {
                "date": datetime.now().astimezone().date().isoformat(),
                "sha256": None,
                "source_file": None,
                "status": "NOT_CONFIGURED",
                "warning": "未配置政策日志；本清单不记录政策快照，最终定性前必须补充权威政策依据。",
            }
        ),
        "files": files,
    }
    output = output_dir / "case_manifest.json"
    output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(output), "file_count": len(files)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
